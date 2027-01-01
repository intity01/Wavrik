package io.github.intity01.wavi.core

import org.json.JSONObject

private const val MAX_CAPTION = 100
private val WEB = Regex("""https?://\S+|www\.\S+""")
private val END_TAGS = Regex("""^(?:\s*#\S+)+\s*$|(?:\s+#\S+)+\s*$""")
private val INSTAGRAM_FILLER = Regex("""(?:Video|Post|Story) by \S+|Video \d+""")

/** JSONObject turns a missing value into the word "null"; this does not. */
fun JSONObject.text(key: String): String = if (isNull(key)) "" else opt(key).toString().trim()

/** The site's own title. Without one: the caption's first line, then the channel and the post's id. */
fun clipTitle(info: JSONObject): String {
    val title = info.text("title")
    if (title.isNotEmpty() && !isFiller(title, info)) return title
    caption(info.text("description")).let { if (it.isNotEmpty()) return it }
    val channel = info.text("channel").ifEmpty { info.text("uploader") }
    return if (channel.isNotEmpty() && info.text("id").isNotEmpty()) "$channel ${info.text("id")}" else title
}

internal fun isFiller(title: String, info: JSONObject): Boolean {
    val id = info.text("id")
    if (id.isNotEmpty() && title.endsWith(" video #$id")) return true
    val site = info.text("extractor_key").ifEmpty { info.text("ie_key") }
    return site.startsWith("Instagram") && INSTAGRAM_FILLER.matches(title)
}

private fun caption(text: String): String {
    for (line in text.lines()) {
        val bare = END_TAGS.replace(WEB.replace(line, ""), "").replace("#", "")
        val words = shorten(bare.split(Regex("\\s+")).filter { it.isNotEmpty() }.joinToString(" "), MAX_CAPTION)
        if (words.any { it.isLetterOrDigit() }) return words
    }
    return ""
}

/** Cuts at a space where it can. Thai vowels and tone marks stay with their letter, and emoji stay whole. */
fun shorten(text: String, limit: Int): String {
    if (text.length <= limit) return text.trimEnd('.', ' ')
    var end = limit
    while (end > 0 && (isMark(text[end]) || text[end].isLowSurrogate())) end--
    val space = text.lastIndexOf(' ', end)
    return text.substring(0, if (space >= limit / 2) space else end).trimEnd('.', ' ')
}

private fun isMark(ch: Char) = ch.category in setOf(
    CharCategory.NON_SPACING_MARK, CharCategory.COMBINING_SPACING_MARK, CharCategory.ENCLOSING_MARK,
)

/** A title as a file name: no characters a file system refuses, and never empty or hidden. */
fun fileName(title: String): String {
    val clean = title.map { if (it in "\\/:*?\"<>|" || it.isISOControl()) ' ' else it }.joinToString("")
    return shorten(clean.split(Regex("\\s+")).filter { it.isNotEmpty() }.joinToString(" ").trimStart('.', ' '), 80).ifEmpty { "Wavi" }
}
