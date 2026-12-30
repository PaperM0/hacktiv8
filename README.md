# hacktiv8 

> **`hacktiv8-ng` — PaperM0's fork, based on upstream [hacktiv8 v1.3.1](https://github.com/overcast302/hacktiv8).**
> Changes over upstream: a headless CLI (`cli.py`) and a cache template for iPhone4,1 / 11B554a (iOS 7.0.4).
> All credit for the exploit work belongs to overcast302 and the upstream contributors.

hacktiv8(formerly A5_Bypass_OSS) is an open-source research project focused on analyzing and experimenting with the iOS activation process. It provides a one-click cross-platform solution for bypassing activation on legacy iOS devices without the need of pwning DFU.

## Disclaimer

This project is intended strictly for research and educational purposes.  
It is not designed for, and must not be used in, production environments or for unlawful activities.  
The authors and contributors take no responsibility for any misuse or damage caused to devices, data, or systems.

## Compatibility

- iOS 9.0 - 10.3.4, not jailbroken
- iOS 8.0 - 8.4.1, not jailbroken (Wi-Fi-only devices)
- iOS 7.0 - 7.1.2, not jailbroken
- iOS 4.0 - 8.4.1, jailbroken

## CLI (this fork)

`cli.py` runs the same exploit back-end as the GUI, without PyQt5:

```bash
python cli.py info
python cli.py activate              # asks for confirmation; add -y to skip
python cli.py activate --attempts 8 --no-template
python cli.py dump-cache cache.plist
```

- `info` — connected device, chosen exploit and availability
- `activate` — run the activation (same flow as "Activate Device")
- `dump-cache` — pull the device's own MobileGestalt cache through the itunesstored path

Additional template: `11B554a` (iPhone4,1 / iOS 7.0.4). Templates are tried first for
their build; if the device does not accept one, the exploit falls back to pulling the
device's own cache as usual.

## Credits
- [pkkf5673](https://github.com/bablaerrr)
- [bl_sbx](https://github.com/hanakim3945/bl_sbx)
- [pymobiledevice3](https://github.com/doronz88/pymobiledevice3)

## License

Refer to the repository license file for licensing details.
