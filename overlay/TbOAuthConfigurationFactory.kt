package net.thunderbird.android.auth

import net.thunderbird.android.BuildConfig
import net.thunderbird.core.common.oauth.OAuthConfiguration
import net.thunderbird.core.common.oauth.OAuthConfigurationFactory

class TbOAuthConfigurationFactory : OAuthConfigurationFactory {
    override fun createConfigurations(): Map<List<String>, OAuthConfiguration> {
        return listOf(google, microsoft)
            .filter { (_, configuration) -> configuration.clientId.isNotEmpty() }
            .toMap()
    }

    private val google = listOf(
        "imap.gmail.com",
        "imap.googlemail.com",
        "smtp.gmail.com",
        "smtp.googlemail.com",
    ) to OAuthConfiguration(
        clientId = "@GOOGLE_CLIENT_ID@",
        scopes = listOf("https://mail.google.com/"),
        authorizationEndpoint = "https://accounts.google.com/o/oauth2/v2/auth",
        tokenEndpoint = "https://oauth2.googleapis.com/token",
        redirectUri = "${BuildConfig.APPLICATION_ID}:/oauth2redirect",
    )

    private val microsoft = listOf(
        "outlook.office365.com",
        "smtp.office365.com",
        "smtp-mail.outlook.com",
    ) to OAuthConfiguration(
        clientId = "@MICROSOFT_CLIENT_ID@",
        scopes = listOf(
            "profile",
            "openid",
            "email",
            "https://outlook.office.com/IMAP.AccessAsUser.All",
            "https://outlook.office.com/SMTP.Send",
            "offline_access",
        ),
        authorizationEndpoint = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        tokenEndpoint = "https://login.microsoftonline.com/common/oauth2/v2.0/token",
        redirectUri = "${BuildConfig.APPLICATION_ID}://oauth2redirect",
    )
}
