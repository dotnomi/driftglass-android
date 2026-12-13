# Driftglass for Android

[Thunderbird for Android](https://github.com/thunderbird/thunderbird-android) with the look of
[Driftglass](https://github.com/dotnomi/driftglass): a pale blue background, rounded cards and a
matching dark mode.

![Message list, message and folder menu in light and dark](screenshots.png)

This is an unofficial build. It is not affiliated with Mozilla or Thunderbird, so please report
problems here and not to them.

## Install

Download the APK from the [latest release](https://github.com/dotnomi/driftglass-android/releases/latest).
It needs Android 7 or newer and installs next to the original Thunderbird.

To get updates automatically, add this page to [Obtainium](https://github.com/ImranR98/Obtainium):

    https://github.com/dotnomi/driftglass-android

To take over your accounts, export the settings in Thunderbird and use "Import K-9 settings" on the
first screen, it reads Thunderbird's files too. Passwords have to be entered again, and accounts that
sign in through the browser have to be added by hand, see below.

Light or dark follows the system and can be
changed under Settings > General settings > Display > Theme.

### Gmail, Outlook and others

Sign-in through the browser only works for apps that are registered with the provider, and this one
isn't.

- **Gmail, Yahoo, AOL, Fastmail:** create an app password in your account and use it as the password.
- **Outlook.com, Hotmail, Microsoft 365:** doesn't work, Microsoft no longer accepts passwords here.
- **Everything else** works with the normal password.

If you build your own version you can register it yourself and set the repository variables
`GOOGLE_CLIENT_ID` and `MICROSOFT_CLIENT_ID`.

## How it stays up to date

There is no copy of the Thunderbird source in this repository, only the changes. Every three hours a
[workflow](.github/workflows/build.yml) looks for a new stable release. If there is one, it

1. downloads that version and applies the theme with `apply.py`,
2. builds the app and starts it in an emulator,
3. signs it and publishes it as a release.

If Thunderbird changed something the theme relies on, that part is left out and listed in the release
notes, so the update still arrives. If nothing works anymore, the workflow opens an issue.

Version `26.0-2` is the second Driftglass build of Thunderbird 26.0.

## Build it yourself

You need the Android SDK and JDK 21.

```bash
git clone --depth 1 --branch THUNDERBIRD_26_0 https://github.com/thunderbird/thunderbird-android
VERSION=26.0 REVISION=1 ./build.sh thunderbird-android driftglass.apk
```

The APK is unsigned. `setup-signing.sh` creates a key and stores it as secrets of the repository,
which the workflow needs to publish releases.

## License

Apache License 2.0, the same as Thunderbird for Android.
