package io.github.intity01.wavi.core

import java.net.URI

private val LINK = Regex("""https?://[^\s<>"']+""", RegexOption.IGNORE_CASE)
private val BARE = Regex("""(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/\S*)?""", RegexOption.IGNORE_CASE)
private const val TAIL = ".,;:!?)]}\u201d\u2019"

/** The first web link inside shared or pasted text, or null. */
fun findLink(text: String): String? {
    val found = LINK.find(text)?.value
        ?: text.trim().takeIf { BARE.matches(it) }?.let { "https://$it" }
        ?: return null
    return found.trimEnd { it in TAIL && !(it == ')' && '(' in found) }.takeIf(::isSafe)
}

private fun isSafe(link: String): Boolean {
    val uri = runCatching { URI(link.replace("|", "%7C").replace("[", "%5B").replace("]", "%5D")) }.getOrNull() ?: return false
    return uri.scheme.lowercase() in setOf("http", "https") && uri.userInfo == null && !uri.host.isNullOrBlank()
}

fun hostOf(link: String): String =
    link.substringAfter("://").substringBefore('/').substringBefore('?').substringBefore(':').lowercase()

/** True when [host] is [domain] or a part of it. "notinstagram.com" is not "instagram.com". */
fun belongsTo(host: String, domain: String) = host == domain || host.endsWith(".$domain")

fun isYouTube(link: String) = belongsTo(hostOf(link), "youtube.com") || hostOf(link) == "youtu.be"
