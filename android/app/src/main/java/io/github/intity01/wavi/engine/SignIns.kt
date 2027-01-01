package io.github.intity01.wavi.engine

import android.content.Context
import android.webkit.CookieManager
import io.github.intity01.wavi.core.SignInSite
import io.github.intity01.wavi.core.cookieFile
import io.github.intity01.wavi.core.signInSite
import io.github.intity01.wavi.data.Settings
import java.io.File

/**
 * Sign-ins stay inside the phone's own web view storage, which only Wavi can read. Passwords never pass through
 * Wavi's code. The engine gets a file with one site's cookies, and that file is gone when the engine is done.
 */
class SignIns(context: Context, private val settings: Settings) {
    private val folder = File(context.noBackupFilesDir, "turn").apply {
        deleteRecursively() // A file left behind by a crash.
        mkdirs()
    }

    fun has(link: String): Boolean = signInSite(link)?.name in settings.choices.value.signedIn

    fun <T> withCookies(link: String, use: (File?) -> T): T {
        val site = signInSite(link)?.takeIf { it.name in settings.choices.value.signedIn } ?: return use(null)
        val header = headerOf(site)
        if (header.isEmpty()) return use(null)
        val file = File.createTempFile("c", ".txt", folder)
        try {
            file.writeText(cookieFile(site.domain, header))
            return use(file)
        } finally {
            file.delete()
        }
    }

    fun remember(site: SignInSite) {
        CookieManager.getInstance().flush()
        settings.change { it.copy(signedIn = it.signedIn + site.name) }
    }

    fun signOut(site: SignInSite) {
        settings.change { it.copy(signedIn = it.signedIn - site.name) }
        val jar = CookieManager.getInstance()
        val names = headerOf(site).split(';').map { it.substringBefore('=').trim() }.filter { it.isNotEmpty() }
        for (page in pagesOf(site)) for (name in names) for (owner in listOf("", "; Domain=.${site.domain}")) {
            jar.setCookie(page, "$name=; Max-Age=0; Path=/; Secure$owner")
        }
        if (settings.choices.value.signedIn.isEmpty()) jar.removeAllCookies(null) // Nothing else to keep: leave no trace.
        jar.flush()
    }

    private fun headerOf(site: SignInSite): String =
        pagesOf(site).mapNotNull { CookieManager.getInstance().getCookie(it) }.flatMap { it.split(';') }
            .map { it.trim() }.filter { it.isNotEmpty() }.distinctBy { it.substringBefore('=') }.joinToString("; ")

    private fun pagesOf(site: SignInSite) = listOf("https://www.${site.domain}/", "https://${site.domain}/", "https://m.${site.domain}/")
}
