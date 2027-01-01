package io.github.intity01.wavi.core

enum class Kind { SOUND, VIDEO }

enum class Stage { QUEUE, LOAD, WORK, STOP, FAIL, OK }

/** Why a clip could not be loaded. The screen turns each one into a sentence and, where there is one, a fix. */
enum class Why { NONE, SIGN_IN, OFFLINE, LIMITED, GONE, COUNTRY, NOT_YET, UNSUPPORTED, NO_CLIP, CHANGED, SPACE, DRM, FORMAT, OTHER }

/** One row of the list. */
data class Item(
    val id: Long,
    val link: String,
    val title: String,
    val by: String = "",
    val site: String = "",
    val kind: Kind = Kind.SOUND,
    val format: String = "MP3",
    val seconds: Int = 0,
    val stage: Stage = Stage.QUEUE,
    val why: Why = Why.NONE,
    val percent: Float = 0f,
    val left: Int = 0,
    val file: String = "",
    val picture: String = "",
    /** Place in the post, for posts whose clips have no link of their own. 0 means the link is the clip. */
    val place: Int = 0,
    /** Set when this row is a new file made from another one. */
    val source: String = "",
    val tone: Int = 0,
    val speed: Int = 100,
) {
    val busy get() = stage == Stage.LOAD || stage == Stage.QUEUE || stage == Stage.WORK
}

data class Song(val link: String, val title: String, val by: String, val seconds: Int, val picture: String, val place: Int)

/** What a link turned out to be. [songs] is filled only when it holds more than one clip. */
data class Clip(
    val link: String,
    val title: String,
    val by: String,
    val site: String,
    val seconds: Int,
    val picture: String,
    val soundOnly: Boolean,
    val songs: List<Song> = emptyList(),
    /** Lines of the sharpest picture on offer. 0 when the site does not say. */
    val lines: Int = 0,
)

val SOUND_FORMATS = listOf("MP3", "M4A", "FLAC")
private val VIDEO_LINES = listOf(1080, 720, 480)

/** Never offers a sharper picture than the clip has. */
fun videoFormats(lines: Int): List<String> = VIDEO_LINES.map { if (lines > 0) minOf(it, lines) else it }.distinct().map { "${it}p" }
