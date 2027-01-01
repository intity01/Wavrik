package io.github.intity01.wavi.core

/** A site people can sign in to inside Wavi. Google refuses sign-in inside other apps, so YouTube is not here. */
data class SignInSite(val name: String, val domain: String, val page: String)

val SIGN_IN_SITES = listOf(
    SignInSite("Instagram", "instagram.com", "https://www.instagram.com/accounts/login/"),
    SignInSite("Facebook", "facebook.com", "https://m.facebook.com/login/"),
    SignInSite("TikTok", "tiktok.com", "https://www.tiktok.com/login"),
    SignInSite("X", "x.com", "https://x.com/i/flow/login"),
    SignInSite("Vimeo", "vimeo.com", "https://vimeo.com/log_in"),
)

fun signInSite(link: String): SignInSite? = SIGN_IN_SITES.firstOrNull { belongsTo(hostOf(link), it.domain) }

/** The site's name for a sentence, or nothing when Wavi has no name for it. */
fun siteOf(link: String): String = signInSite(link)?.name ?: if (isYouTube(link)) "YouTube" else ""

/** The engine's cookie file, for one site only. [header] is "name=value; name=value". */
fun cookieFile(domain: String, header: String): String = buildString {
    append("# Netscape HTTP Cookie File\n")
    for (pair in header.split(';')) {
        val name = pair.substringBefore('=', "").trim()
        val value = pair.substringAfter('=', "").trim()
        if (name.isEmpty() || (name + value).any { it.isISOControl() }) continue
        append(".$domain\tTRUE\t/\tTRUE\t0\t$name\t$value\n")
    }
}
