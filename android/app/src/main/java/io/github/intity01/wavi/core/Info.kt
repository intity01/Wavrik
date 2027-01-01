package io.github.intity01.wavi.core

import org.json.JSONObject

private val SOUND_SITES = listOf("Soundcloud", "Bandcamp", "Mixcloud", "Audiomack", "ApplePodcasts")

/** Reads what the engine says about a link. */
fun readClip(link: String, json: String): Clip {
    val info = JSONObject(json)
    val songs = songsOf(link, info)
    val only = songs.singleOrNull()
    val site = siteName(info.text("extractor_key"))
    return Clip(
        link = only?.link ?: link,
        title = (if (only != null && info.text("title").isEmpty()) only.title else clipTitle(info)).ifEmpty { site },
        by = makerOf(info).ifEmpty { only?.by.orEmpty() },
        site = site,
        seconds = only?.seconds ?: info.optDouble("duration", 0.0).toInt(),
        picture = pictureOf(info).ifEmpty { songs.firstOrNull { it.picture.isNotEmpty() }?.picture.orEmpty() },
        soundOnly = isSoundOnly(info),
        songs = if (songs.size > 1) songs else emptyList(),
        lines = sharpest(info),
    )
}

private fun songsOf(link: String, info: JSONObject): List<Song> {
    val entries = info.optJSONArray("entries") ?: return emptyList()
    return (0 until entries.length()).mapNotNull { n ->
        val entry = entries.optJSONObject(n) ?: return@mapNotNull null
        val own = entry.text("url").ifEmpty { entry.text("webpage_url") }
        // The clips of one post may all name the post itself, or only a media file that soon expires.
        val hasOwn = own.startsWith("http") && own != link && own != info.text("webpage_url") && entry.text("_type").startsWith("url")
        Song(
            link = if (hasOwn) own else link,
            title = clipTitle(entry).takeUnless { it.isEmpty() || isFiller(it, entry) } ?: "${clipTitle(info)} ${n + 1}".trim(),
            by = makerOf(entry).ifEmpty { makerOf(info) },
            seconds = entry.optDouble("duration", 0.0).toInt(),
            picture = pictureOf(entry),
            place = if (hasOwn) 0 else n + 1,
        )
    }
}

private fun sharpest(info: JSONObject): Int {
    val formats = info.optJSONArray("formats") ?: return 0
    return (0 until formats.length()).maxOfOrNull { linesOf(formats.getJSONObject(it)) } ?: 0
}

/** The short side, so a tall clip counts the same as a wide one. */
fun linesOf(info: JSONObject): Int =
    if (info.text("vcodec") == "none") 0 else minOf(info.optInt("width", 0), info.optInt("height", 0))

fun makerOf(info: JSONObject): String = info.text("artist").ifEmpty { info.text("uploader") }.ifEmpty { info.text("channel") }

private fun isSoundOnly(info: JSONObject): Boolean {
    val formats = info.optJSONArray("formats")
    if (formats == null || formats.length() == 0) return SOUND_SITES.any { info.text("extractor_key").startsWith(it) }
    return (0 until formats.length()).all { formats.getJSONObject(it).text("vcodec") == "none" }
}

private fun pictureOf(info: JSONObject): String {
    val last = info.optJSONArray("thumbnails")?.let { it.optJSONObject(it.length() - 1)?.text("url") }.orEmpty()
    return info.text("thumbnail").ifEmpty { last }.replaceFirst("http://", "https://")
}

/** "YoutubeTab" is the engine's word; people know the site as YouTube. */
fun siteName(key: String): String = when {
    key.startsWith("Youtube") -> "YouTube"
    key.startsWith("Soundcloud") -> "SoundCloud"
    key.startsWith("TikTok") -> "TikTok"
    key.startsWith("Twitter") -> "X"
    key == "Generic" || key.isEmpty() -> ""
    else -> listOf("Instagram", "Facebook", "Pinterest", "Vimeo", "Bandcamp", "Twitch").firstOrNull { key.startsWith(it) } ?: key
}
