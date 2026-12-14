#include "horse_game.h"

#include <Preferences.h>
#include <initializer_list>
#include <limits>

namespace
{
  constexpr char kStorage[] = "lubo-horse";
  constexpr char kWalletKey[] = "wallet";
  constexpr uint32_t kWalletMagic = 0x48525331;
  constexpr uint32_t kWalletVersion = 1;

  struct Wallet
  {
    uint32_t magic;
    uint32_t version;
    uint32_t carrots;
    uint32_t checksum;
  };
  static_assert(sizeof(Wallet) == 16, "The wallet has no padding bytes.");

  horse_game::Clips clips;
  horse_game::State currentState = horse_game::State::Wake;
  uint16_t currentFrame = 0;
  uint32_t balance = 0;
  uint32_t changes = 0;
  uint32_t displayedAt = 0;
  bool isActive = false;
  bool isPaused = false;
  bool awaitingDisplay = false;
  bool walletLoaded = false;
  bool storageReady = false;

  uint32_t checksum(const Wallet &wallet)
  {
    uint32_t hash = 2166136261u;
    for (uint32_t value : {wallet.magic, wallet.version, wallet.carrots})
      for (unsigned byte = 0; byte < 4; ++byte)
      {
        hash ^= (value >> (byte * 8)) & 0xffu;
        hash *= 16777619u;
      }
    return hash;
  }

  Wallet makeWallet(uint32_t count)
  {
    Wallet wallet{kWalletMagic, kWalletVersion, count, 0};
    wallet.checksum = checksum(wallet);
    return wallet;
  }

  void setStorageReady(bool ready)
  {
    if (storageReady != ready) { storageReady = ready; ++changes; }
  }

  bool persist(uint32_t count)
  {
    Preferences storage;
    if (!storage.begin(kStorage, false))
    {
      setStorageReady(false);
      return false;
    }
    const Wallet wallet = makeWallet(count);
    // One NVS blob keeps the entire balance record together across power loss.
    const bool saved = storage.putBytes(kWalletKey, &wallet, sizeof(wallet)) == sizeof(wallet);
    storage.end();
    setStorageReady(saved);
    if (!saved) return false;
    balance = count;
    ++changes;
    return true;
  }

  uint16_t frameCount(horse_game::State state)
  {
    using horse_game::State;
    switch (state)
    {
      case State::Wake: return clips.wake;
      case State::Idle: return clips.idle;
      case State::Eat: return clips.eat;
      case State::Happy: return clips.happy;
    }
    return 1;
  }

  void start(horse_game::State state)
  {
    currentState = state;
    currentFrame = 0;
    awaitingDisplay = true;
    ++changes;
  }
}

namespace horse_game
{
  bool begin(uint32_t initialCarrots, const Clips &configuration)
  {
    clips = configuration;
    if (clips.wake == 0) clips.wake = 1;
    if (clips.idle == 0) clips.idle = 1;
    if (clips.eat == 0) clips.eat = 1;
    if (clips.happy == 0) clips.happy = 1;
    if (clips.frameMs == 0) clips.frameMs = 1;
    currentState = State::Wake;
    currentFrame = 0;
    balance = 0;
    displayedAt = 0;
    isActive = false;
    isPaused = false;
    awaitingDisplay = false;
    walletLoaded = false;
    storageReady = false;
    ++changes;

    Preferences storage;
    if (!storage.begin(kStorage, false)) return false;
    if (storage.isKey(kWalletKey))
    {
      Wallet wallet{};
      const bool loaded = storage.getBytesLength(kWalletKey) == sizeof(wallet) &&
          storage.getBytes(kWalletKey, &wallet, sizeof(wallet)) == sizeof(wallet);
      storage.end();
      if (!loaded || wallet.magic != kWalletMagic || wallet.version != kWalletVersion ||
          wallet.checksum != checksum(wallet)) return false;
      balance = wallet.carrots;
      walletLoaded = true;
      setStorageReady(true);
      return true;
    }
    const Wallet wallet = makeWallet(initialCarrots);
    const bool saved = storage.putBytes(kWalletKey, &wallet, sizeof(wallet)) == sizeof(wallet);
    storage.end();
    if (!saved) return false;
    balance = initialCarrots;
    walletLoaded = true;
    setStorageReady(true);
    return true;
  }

  void open(uint32_t now)
  {
    isActive = true;
    isPaused = false;
    displayedAt = now;
    start(State::Wake);
  }

  void close()
  {
    isPaused = false;
    if (!isActive) return;
    isActive = false;
    awaitingDisplay = false;
    ++changes;
  }

  void pause()
  {
    if (!isActive || isPaused) return;
    isPaused = true;
  }

  void resume()
  {
    if (!isActive || !isPaused) return;
    isPaused = false;
    awaitingDisplay = true;
    ++changes;
  }

  void update(uint32_t now)
  {
    if (!isActive || isPaused || awaitingDisplay || now - displayedAt < clips.frameMs) return;
    const uint16_t count = frameCount(currentState);
    if (static_cast<uint32_t>(currentFrame) + 1 < count)
    {
      ++currentFrame;
      awaitingDisplay = true;
      ++changes;
      return;
    }
    switch (currentState)
    {
      case State::Wake: start(State::Idle); break;
      case State::Eat: start(State::Happy); break;
      case State::Happy: start(State::Idle); break;
      case State::Idle:
        if (count > 1) start(State::Idle);
        else displayedAt = now; // A static fallback needs no repeated E-Ink write.
        break;
    }
  }

  bool feed(uint32_t now)
  {
    (void)now;
    if (!isActive || isPaused || currentState != State::Idle || !walletLoaded || balance == 0)
      return false;
    if (!persist(balance - 1)) return false;
    start(State::Eat);
    return true;
  }

  bool awardCarrots(uint32_t amount)
  {
    if (!walletLoaded) return false;
    const uint32_t maximum = std::numeric_limits<uint32_t>::max();
    const uint32_t next = amount > maximum - balance ? maximum : balance + amount;
    if (next == balance) return true;
    return persist(next);
  }

  void onFrameDisplayed(uint32_t now)
  {
    if (!isActive || isPaused || !awaitingDisplay) return;
    displayedAt = now;
    awaitingDisplay = false;
  }

  State state() { return currentState; }
  uint16_t frameIndex() { return currentFrame; }
  uint32_t carrots() { return balance; }
  uint32_t revision() { return changes; }
  bool active() { return isActive; }
  bool storageAvailable() { return walletLoaded && storageReady; }
}
