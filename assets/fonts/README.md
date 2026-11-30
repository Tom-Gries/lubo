# UI-Schrift

Die Oberfläche verwendet **Noto Sans in 16 Pixeln**. Die generierte LVGL-Schrift enthält ASCII und Latin-1, einschließlich **Ä Ö Ü ä ö ü ß**. Sie wird mit einem Bit pro Pixel für das monochrome Display erzeugt.

- Originaldatei: `NotoSans.ttf`, unverändert aus dem offiziellen [Google-Fonts-Repository](https://github.com/google/fonts/tree/8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5/ofl/notosans).
- Lizenz: [SIL Open Font License 1.1](OFL.txt).
- Firmwaredatei: `src/fonts/lubo_sans_16.c`; die TTF-Datei wird nicht auf den ESP übertragen.
- Konverter: offizielles [lv_font_conv](https://github.com/lvgl/lv_font_conv), Version 1.5.3.

Bei Bedarf im Projektwurzelordner neu erzeugen:

```powershell
pnpm dlx lv_font_conv@1.5.3 --font assets/fonts/NotoSans.ttf --size 16 --bpp 1 --format lvgl --range '0x20-0x7E,0xA0-0xFF' --no-compress --lv-include lvgl.h --lv-font-name lubo_sans_16 --output src/fonts/lubo_sans_16.c
```

Die C++-Dateien und Texte werden als UTF-8 gespeichert. Die Schrift wird in `chat_ui.cpp` am Screen gesetzt und an Nachrichten und Eingabefeld vererbt. Für normale Firmware-Builds ist kein Fontkonverter nötig: Die generierte C-Datei gehört bereits zum Projekt.
