#!/usr/bin/env python3
"""Puts Driftglass on top of a Thunderbird for Android checkout.

Steps marked as required stop the build when they no longer fit. Everything else
is only looks: if upstream changed the code too much, the step is skipped with a
warning, so a new version still gets built. If the result doesn't compile, try
again with --simple.
"""
import argparse
import os
import pathlib
import re
import shutil
import sys
import tomllib

HERE = pathlib.Path(__file__).resolve().parent
APP_ID = "io.github.dotnomi.driftglass"

BOLT = "components/ui/bolt/src/commonMain/kotlin/net/thunderbird/components/ui/bolt"
THEME = "core/ui/legacy/theme2/thunderbird/src/main/res"
LEGACY_UI = "legacy/ui/legacy/src/main"

steps = []


class DoesNotFit(Exception):
    pass


def step(title, required=False, code=False):
    """`code` marks steps that patch Kotlin files and could break the build."""
    def register(function):
        steps.append((title, required, code, function))
        return function
    return register


class Source:
    def __init__(self, root, version, revision):
        self.root = pathlib.Path(root).resolve()
        self.version = version
        self.revision = revision

    def path(self, name):
        path = self.root / name
        if not path.exists():
            raise DoesNotFit(f"{name} is gone")
        return path

    def replace(self, name, *changes):
        """Applies (pattern, replacement) pairs. Writes nothing unless all of them match."""
        path = self.path(name)
        text = path.read_text()
        for pattern, replacement in changes:
            text, count = re.subn(pattern, lambda match: match.expand(replacement), text, flags=re.MULTILINE)
            if not count:
                raise DoesNotFit(f"no match for {pattern!r} in {name}")
        path.write_text(text)

    def copy(self, overlay_file, name):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(HERE / "overlay" / overlay_file, target)


def load_colors():
    return tomllib.loads((HERE / "colors.toml").read_text())


# ---- Identity ----

@step("App id and version", required=True)
def app_id(source):
    gradle = "app-thunderbird/build.gradle.kts"
    code = re.search(r"^\s+versionCode = (\d+)$", source.path(gradle).read_text(), re.MULTILINE)
    if not code:
        raise DoesNotFit("versionCode not found")

    # Leaves room for theme updates between two Thunderbird versions
    version_code = int(code[1]) * 100 + source.revision
    source.replace(
        gradle,
        (r'^(\s+applicationId = )"net\.thunderbird\.android"$', rf'\1"{APP_ID}"'),
        (r"^(\s+versionCode = )\d+$", rf"\g<1>{version_code}"),
        (r'^(\s+versionName = )".*"$', rf'\1"{source.version}-{source.revision}"'),
        (r'(CLIENT_INFO_APP_NAME", )"\\"Thunderbird for Android\\""', r'\1"\\"Driftglass\\""'),
    )


@step("App name", required=True)
def app_name(source):
    source.replace(
        "app-thunderbird/src/main/res/values/strings.xml",
        (r'(<string name="(?:app|brand)_name"[^>]*>)Thunderbird<', r"\1Driftglass<"),
    )


@step("Icons", required=True)
def icons(source):
    source.copy("logo.xml", f"{THEME}/drawable/ic_app_logo.xml")
    source.copy("logo_monochrome.xml", f"{THEME}/drawable/ic_app_logo_monochrome.xml")
    source.copy("notification.xml", f"{THEME}/drawable/ic_logo_thunderbird_white.xml")
    source.copy("logo.xml", "components/ui/bolt/src/commonMain/composeResources/drawable/bolt_thunderbird_logo.xml")

    app = "app-thunderbird/src/main/res"
    source.copy("launcher_background.xml", f"{app}/drawable/driftglass_launcher_background.xml")
    source.copy("launcher_foreground.xml", f"{app}/drawable/driftglass_launcher_foreground.xml")
    source.copy("launcher.xml", f"{app}/mipmap-anydpi-v26/ic_launcher.xml")
    for image in source.root.glob(f"{app}/mipmap-*dpi/ic_launcher.*"):
        image.unlink()
    for image in (HERE / "overlay").glob("mipmap-*/ic_launcher.png"):
        source.copy(image.relative_to(HERE / "overlay"), f"{app}/{image.parent.name}/ic_launcher.png")


@step("Sign-in", required=True)
def sign_in(source):
    """Thunderbird's client ids belong to Thunderbird. Providers without an id of our own use passwords."""
    kotlin = (HERE / "overlay/TbOAuthConfigurationFactory.kt").read_text()
    for name in ("GOOGLE_CLIENT_ID", "MICROSOFT_CLIENT_ID"):
        client_id = os.environ.get(name, "").strip()
        if not re.fullmatch(r"[\w.-]*", client_id):
            raise DoesNotFit(f"{name} looks wrong")
        kotlin = kotlin.replace(f"@{name}@", client_id)
    source.path(
        "app-thunderbird/src/release/kotlin/net/thunderbird/android/auth/TbOAuthConfigurationFactory.kt",
    ).write_text(kotlin)


@step("Note on the welcome screen")
def welcome_note(source):
    notes = {
        "values": "Unofficial app based on Thunderbird for Android. Not affiliated with Mozilla or Thunderbird.",
        "values-de": "Inoffizielle App auf Basis von Thunderbird für Android. Nicht mit Mozilla oder Thunderbird verbunden.",
    }
    res = "feature/onboarding/welcome/src/main/res"
    pattern = re.compile(r'^\s*<string name="onboarding_welcome_developed_by">.*?</string>\n', re.MULTILINE | re.DOTALL)
    if not pattern.search(source.path(f"{res}/values/strings.xml").read_text()):
        raise DoesNotFit("text not found")
    for file in source.root.glob(f"{res}/values*/strings.xml"):
        note = notes.get(file.parent.name)
        line = f'    <string name="onboarding_welcome_developed_by">{note}</string>\n' if note else ""
        file.write_text(pattern.sub(line, file.read_text()))


@step("No Thundermail sign-in", code=True)
def no_thundermail(source):
    """Needs Thunderbird's client id. "Get started" goes directly to the normal account setup."""
    source.replace(
        "feature/onboarding/main/src/main/kotlin/app/k9mail/feature/onboarding/main/navigation/OnboardingNavHost.kt",
        (r"onStartClick = \{ onFinish\(OnboardingRoute\.ThundermailAddAccount\) \}",
         "onStartClick = { navController.navigateToAccountSetup() }"),
    )
    source.replace(
        "feature/thundermail/api/src/main/kotlin/net/thunderbird/feature/thundermail/ui/component/"
        "ThundermailButtonPanel.kt",
        (r"^( +)ButtonOutlined\(\n +text = stringResource\(R\.string\.feature_thundermail_button_panel_sign_in\),\n"
         r"(?:\1 .*\n)+\1\)\n", ""),
    )


@step("Links", required=True)
def links(source):
    """Support requests for this app shouldn't end up at Mozilla."""
    project = "https://github.com/dotnomi/driftglass-android"
    source.replace(
        f"{LEGACY_UI}/res/values/constants.xml",
        (r'(<string name="app_(?:webpage|source)_url"[^>]*>)[^<]*', rf"\g<1>{project}"),
        (r'(<string name="user_forum_url"[^>]*>)[^<]*', rf"\g<1>{project}/issues"),
    )


@step("No donation requests", required=True)
def no_donations(source):
    """Same switch K-9 Mail uses. Otherwise the app asks for donations to "Driftglass"."""
    source.replace(
        "app-thunderbird/build.gradle.kts",
        (r'("fossImplementation"\(projects\.feature\.funding\.)link\)', r"\1noop)"),
    )


# ---- Looks ----

@step("Colours")
def colors(source):
    # These two have their words the other way round in the XML theme
    xml_names = {"inverseSurface": "SurfaceInverse", "inverseOnSurface": "OnSurfaceInverse",
                 "inversePrimary": "PrimaryInverse"}
    path = source.path(f"{THEME}/values/colors.xml")
    text = path.read_text()
    missing = []
    for mode, palette in load_colors().items():
        for role, color in palette.items():
            if role.lower().endswith(("info", "infocontainer")):
                continue
            name = mode + xml_names.get(role, role[0].upper() + role[1:])
            text, count = re.subn(rf'(<color name="{name}">)#\w+', rf"\g<1>{color}", text)
            if not count:
                missing.append(name)
    path.write_text(text)
    if missing:
        raise DoesNotFit("unknown colours: " + ", ".join(missing))


@step("Colours (Compose)")
def compose_colors(source):
    path = source.path(f"{BOLT}/theme/thunderbird/ThemeColors.kt")
    text = path.read_text()
    missing = []
    for mode, palette in load_colors().items():
        # The navigation drawer uses this role and should look like the background
        palette["surfaceContainerLow"] = palette["surfaceContainer"]
        start = text.find(f"val {mode}ThemeColorScheme")
        if start < 0:
            raise DoesNotFit(f"{mode} colours not found")
        end = text.index("\n)", start)
        block = text[start:end]
        for role, color in palette.items():
            block, count = re.subn(rf"(\b{role} = Color\(color = )0x\w+", rf"\g<1>0xFF{color[1:]}", block)
            if not count and "Fixed" not in role:
                missing.append(f"{mode} {role}")
        text = text[:start] + block + text[end:]
    path.write_text(text)
    if missing:
        raise DoesNotFit("unknown colours: " + ", ".join(missing))


@step("Cards", code=True)
def cards(source):
    """Every screen shows its content as a rounded card below the toolbar."""
    source.replace(
        "legacy/ui/base/src/main/java/com/fsck/k9/ui/base/BaseActivity.kt",
        (r"contentContainer\.updatePadding\(", "contentContainer.floatAsCard("),
        (r"^(\s+)(setSupportActionBar\(toolbar\))$", r"\1\2\n\1coordinatorLayout.showCardBackground()"),
    )
    source.copy("Card.kt", "legacy/ui/base/src/main/java/com/fsck/k9/ui/base/Card.kt")


@step("Cards (Compose)", code=True)
def compose_cards(source):
    source.replace(
        f"{BOLT}/template/Scaffold.kt",
        (r"^(\s+)content = content,$",
         r"\1containerColor = BoltTheme.colors.surfaceContainer,\n"
         r"\1content = { padding -> ScaffoldCard(padding, content) },"),
        (r"^import net\.thunderbird\.components\.ui\.bolt\.theme\.BoltTheme\n", r"\g<0>"),
    )
    source.copy("ScaffoldCard.kt", f"{BOLT}/template/ScaffoldCard.kt")


@step("Round compose button")
def compose_button(source):
    source.replace(
        f"{THEME}/values/themes.xml",
        (r'^(\s+)<item name="appLogo">.*$',
         r'\g<0>\n\1<item name="floatingActionButtonStyle">@style/Widget.Driftglass.ComposeButton</item>'),
    )
    source.copy("styles.xml", f"{THEME}/values/driftglass.xml")


@step("Message list", code=True)
def message_list(source):
    item = f"{LEGACY_UI}/java/com/fsck/k9/ui/messagelist/item"
    source.replace(
        f"{item}/MessageViewHolderColors.kt",
        (r"( read = .*attr\.)colorOutline", r"\1colorOnSurface"),
        (r"(previewActiveText = .*attr\.)colorOnSecondary\b", r"\1colorOnSecondaryContainer"),
    )
    # Unread: blue subject and date
    source.replace(
        f"{item}/MessageViewHolder.kt",
        (r"^(\s+)val foregroundColor = .*$",
         r"\g<0>\n\1val accentColor = if (isRead || isSelected || isActive) {\n"
         r"\1    foregroundColor\n\1} else {\n"
         r"\1    com.google.android.material.color.MaterialColors.getColor(\n"
         r"\1        itemView,\n\1        androidx.appcompat.R.attr.colorPrimary,\n\1    )\n\1}"),
        (r"previewView\.setTextColor\(foregroundColor\)",
         "previewView.setTextColor(if (appearance.senderAboveSubject) accentColor else foregroundColor)"),
        (r"subjectView\.setTextColor\(foregroundColor\)",
         "subjectView.setTextColor(if (appearance.senderAboveSubject) foregroundColor else accentColor)"),
        (r"dateView\.setTextColor\(foregroundColor\)", "dateView.setTextColor(accentColor)"),
    )


@step("Message list (Compose)", code=True)
def compose_message_list(source):
    source.replace(
        "feature/mail/message/list/api/src/main/kotlin/net/thunderbird/feature/mail/message/list/ui/component/"
        "organism/MessageItemDefaults.kt",
        (r"(fun readMessageItemColors\(\s+containerColor: Color = BoltTheme\.colors\.)surfaceContainerLow\b", r"\1surface"),
    )


@step("Dark message text", code=True)
def dark_message(source):
    """The card colour behind mails, both for the current and the older message styles."""
    card = load_colors()["dark"]["surface"]
    source.replace(
        "feature/mail/message/reader/impl/src/commonMain/kotlin/net/thunderbird/feature/mail/message/reader/impl/"
        "css/DefaultGlobalCssStyleProvider.kt",
        (r"background: #121212", f"background: {card}"),
        (r"^(class|internal class) DefaultGlobalCssStyleProvider private constructor\(\n",
         r"\g<0>    useDarkMode: Boolean,\n"),
        (r"^(\s+\|)  body \{ font-size: 0\.9rem; \}\n",
         rf'\g<0>\1  ${{if (useDarkMode) "html, body {{ background: {card}; }}" else ""}}\n'),
        (r"^(\s+)(override fun create\(htmlSettings: HtmlSettings\): CssStyleProvider = "
         r"DefaultGlobalCssStyleProvider\()$", r"\1\2\n\1    useDarkMode = htmlSettings.useDarkMode,"),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", help="Thunderbird checkout, gets modified")
    parser.add_argument("--version", required=True, help="Thunderbird version, e.g. 26.0")
    parser.add_argument("--revision", type=int, default=1, choices=range(1, 100), metavar="N",
                        help="build number for this version")
    parser.add_argument("--simple", action="store_true", help="leave out everything that patches code")
    parser.add_argument("--skipped", type=pathlib.Path, help="write the skipped steps to this file")
    args = parser.parse_args()

    source = Source(args.source, args.version, args.revision)
    skipped = []
    for title, required, code, function in steps:
        if code and args.simple:
            print(f"left out {title}")
            skipped.append(title)
            continue
        try:
            function(source)
            print(f"ok       {title}")
        except DoesNotFit as problem:
            if required:
                sys.exit(f"::error::{title}: {problem}")
            print(f"::warning::Skipped {title}: {problem}")
            skipped.append(title)

    if args.skipped:
        args.skipped.write_text("".join(f"- {title}\n" for title in skipped))


if __name__ == "__main__":
    main()
