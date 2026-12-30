#!/usr/bin/env python3
"""hacktiv8-ng — headless command line front-end for hacktiv8.

Uses the same exploit back-end as the GUI (main.py):

    python cli.py info                          # inspect the connected device
    python cli.py activate [--attempts N] [--no-template] [-y]
    python cli.py dump-cache [OUTFILE]          # pull the device's own MobileGestalt cache
"""
import argparse
import asyncio
import sys


def _eprint(*args, **kwargs):
    print(*args, file=sys.stderr, **kwargs)


async def _lockdown():
    from pymobiledevice3.lockdown import create_using_usbmux
    return await create_using_usbmux()


def _describe(values):
    print(f"Device   : {values.get('ProductType')}  ({values.get('ProductVersion')} / {values.get('BuildVersion')})")
    print(f"UDID     : {values.get('UniqueDeviceID')}")
    print(f"State    : {values.get('ActivationState')}")


async def cmd_info(args):
    from exploits import get_exploit
    from exploits.common import parse_version

    try:
        lockdown = await _lockdown()
    except Exception as exc:
        _eprint(f'No device connected: {exc}')
        return 1

    try:
        values = await lockdown.get_value()
        _describe(values)
        version = parse_version(values.get('ProductVersion', '0'))
        cls = await get_exploit(version, lockdown.udid)
        if cls is None:
            print('Exploit  : none (unsupported iOS version)')
            return 0
        available = await cls.available(values.get('ProductType'), values.get('BuildVersion'), lockdown.udid)
        print(f'Exploit  : {cls.name}  available={available}')
        return 0
    finally:
        await lockdown.close()


async def cmd_activate(args):
    from exploits import get_exploit
    from exploits.common import parse_version

    lockdown = await _lockdown()
    try:
        values = await lockdown.get_value()
        _describe(values)

        if values.get('ActivationState') == 'Activated':
            print('Device is already activated.')
            return 0

        version = parse_version(values.get('ProductVersion', '0'))
        cls = await get_exploit(version, lockdown.udid)
        if cls is None:
            _eprint('Unsupported iOS version')
            return 2
        if not await cls.available(values.get('ProductType'), values.get('BuildVersion'), lockdown.udid):
            _eprint('Exploit not available: ' + cls.unavailable.format(
                product=values.get('ProductType'), version=values.get('ProductVersion')))
            return 2

        if not args.yes:
            print('The device will reboot during activation.')
            if input('Proceed? [y/N] ').strip().lower() not in ('y', 'yes'):
                print('Cancelled.')
                return 1

        exp = cls(log=lambda message: print(message, flush=True),
                  attempts=args.attempts,
                  template=not args.no_template)
        await exp.run(lockdown)
        print('Done!')
        return 0
    finally:
        try:
            await lockdown.close()
        except Exception:
            pass


async def cmd_dump_cache(args):
    from exploits.common import parse_version, resource_data
    from exploits.itunesstored.itunesstored import ItunesstoredExploit, build_db_from_sql

    lockdown = await _lockdown()
    try:
        values = await lockdown.get_value()
        version = parse_version(values.get('ProductVersion', '0'))
        if not ItunesstoredExploit.supports(version):
            _eprint('dump-cache needs the itunesstored path (iOS 7.0 - 10.3.4)')
            return 2

        if version >= (10, 3):
            target = ('/private/var/containers/Shared/SystemGroup/systemgroup.com.apple.mobilegestaltcache'
                      '/Library/Caches/com.apple.MobileGestalt.plist')
        else:
            target = '/private/var/mobile/Library/Caches/com.apple.MobileGestalt.plist'

        sql = resource_data('exploits/itunesstored/payload.sql' if version >= (8,)
                            else 'exploits/itunesstored/payload_ios7.sql')
        pull_db = build_db_from_sql(sql, target, '/private/var/mobile/Media/Downloads/pulled.plist')
        exp = ItunesstoredExploit(log=lambda message: print(message, flush=True))
        lockdown, cache = await exp.pull_cache(lockdown, pull_db)
        if cache is None:
            _eprint('Failed to pull the cache')
            return 1

        out = args.output or f"{values.get('ProductType')}_{values.get('BuildVersion')}_MobileGestalt.plist"
        with open(out, 'wb') as f:
            f.write(cache)
        print(f'Wrote {out} ({len(cache)} bytes)')

        import plistlib
        try:
            parsed = plistlib.loads(cache)
            print('CacheVersion:', parsed.get('CacheVersion'),
                  ' CacheUUID:', parsed.get('CacheUUID'),
                  ' CacheData:', len(parsed.get('CacheData', b'')), 'bytes')
        except Exception as exc:
            print('Warning: could not parse plist:', exc)
        return 0
    finally:
        try:
            await lockdown.close()
        except Exception:
            pass


def build_parser():
    parser = argparse.ArgumentParser(
        prog='hacktiv8-ng',
        description='Headless CLI for hacktiv8 — legacy iOS hactivation (iOS 4 - 10.3.4).',
    )
    sub = parser.add_subparsers(dest='command', required=True)

    info = sub.add_parser('info', help='show connected device and chosen exploit')
    info.set_defaults(func=cmd_info)

    activate = sub.add_parser('activate', help='activate the connected device')
    activate.add_argument('--attempts', type=int, default=5)
    activate.add_argument('--no-template', action='store_true',
                          help='skip the cache template, always pull the device own cache')
    activate.add_argument('-y', '--yes', action='store_true', help='do not ask for confirmation')
    activate.set_defaults(func=cmd_activate)

    dump = sub.add_parser('dump-cache', help="pull the device's own MobileGestalt cache")
    dump.add_argument('output', nargs='?', default=None)
    dump.set_defaults(func=cmd_dump_cache)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return asyncio.run(args.func(args))


if __name__ == '__main__':
    sys.exit(main())
