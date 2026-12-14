#pragma once
#include <cstddef>
#include <cstring>
#include <deque>
#include <vector>
struct HostQueue
{
  size_t capacity;
  size_t itemSize;
  std::deque<std::vector<unsigned char>> entries;
};
using QueueHandle_t = HostQueue *;
inline QueueHandle_t xQueueCreate(size_t capacity, size_t itemSize)
{
  return new HostQueue{capacity, itemSize, {}};
}
inline int xQueueSend(QueueHandle_t queue, const void *item, unsigned)
{
  if (queue->entries.size() >= queue->capacity) return 0;
  const auto *bytes = static_cast<const unsigned char *>(item);
  queue->entries.emplace_back(bytes, bytes + queue->itemSize);
  return 1;
}
inline int xQueueReceive(QueueHandle_t queue, void *item, unsigned)
{
  if (queue->entries.empty()) return 0;
  std::memcpy(item, queue->entries.front().data(), queue->itemSize);
  queue->entries.pop_front();
  return 1;
}
inline void xQueueReset(QueueHandle_t queue) { queue->entries.clear(); }
inline void vQueueDelete(QueueHandle_t queue) { delete queue; }
