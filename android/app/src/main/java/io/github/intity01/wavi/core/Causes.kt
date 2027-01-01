package io.github.intity01.wavi.core

// The order matters: an earlier line wins. Same order as friendly_error in the Windows app.
private val CAUSES = listOf(
    Why.SPACE to listOf("no space left", "disk full", "not enough space", "errno 28]", "enospc"),
    Why.OFFLINE to listOf("getaddrinfo", "failed to resolve", "name or service not known", "name resolution", "no address associated"),
    Why.DRM to listOf("drm", "protected content"),
    Why.UNSUPPORTED to listOf("unsupported url"),
    Why.LIMITED to listOf("not a bot"),
    Why.SIGN_IN to listOf("private", "login", "log in", "sign in", "members-only", "join this channel", "age restricted", "age-restricted"),
    Why.LIMITED to listOf("429", "too many requests", "rate limit", "rate-limit"),
    Why.LIMITED to listOf("error 403", "access denied", "forbidden"),
    Why.CHANGED to listOf("error code: 152", "needs to be reloaded", "unable to extract"),
    Why.COUNTRY to listOf("in your country", "in your location", "from your location", "geo restrict", "geo-restrict", "in your region"),
    Why.NOT_YET to listOf("live event will begin", "premieres in", "has not started", "not yet started", "is upcoming"),
    Why.GONE to listOf(
        "video unavailable", "video is unavailable", "has been removed", "been deleted", "no longer available", "is not available",
        "account has been terminated", "http error 404", "http error 410",
    ),
    Why.NO_CLIP to listOf("no video could be found", "there is no video", "no media found"),
    Why.FORMAT to listOf("requested format", "no video formats"),
    Why.OFFLINE to listOf("timed out", "timeout", "connection reset", "network is unreachable", "connection aborted", "connection refused"),
    Why.CHANGED to listOf("please report this issue on"),
)

private val WEB = Regex("""https?://\S+""")

/** Reads the engine's message. Links are dropped first, so words inside an address never decide the cause. */
fun causeOf(message: String): Why {
    val errors = message.lines().filter { it.startsWith("ERROR") }.ifEmpty { message.lines() }
    val lower = WEB.replace(errors.joinToString("\n"), "").lowercase()
    return CAUSES.firstOrNull { (_, terms) -> terms.any { it in lower } }?.first ?: Why.OTHER
}

private val FINAL = setOf(Why.SPACE, Why.OFFLINE, Why.GONE, Why.COUNTRY, Why.NOT_YET)

/** True when asking the site in another way could still work. */
fun isWorthAnotherWay(why: Why) = why !in FINAL
