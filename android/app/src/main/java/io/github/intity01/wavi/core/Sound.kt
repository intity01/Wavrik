package io.github.intity01.wavi.core

import java.util.Locale
import kotlin.math.pow

fun pitchOf(tone: Int): Double = 2.0.pow(tone / 12.0)

/** Rubber Band changes the key and the speed apart, as in the Windows app. [speed] is in percent, 100 is the original. */
fun soundFilter(tone: Int, speed: Int): String =
    String.format(Locale.ROOT, "rubberband=tempo=%.4f:pitch=%.6f:pitchq=quality", speed / 100.0, pitchOf(tone))

fun codecFor(extension: String): List<String>? = when (extension.lowercase()) {
    "mp3" -> listOf("-c:a", "libmp3lame", "-q:a", "0", "-id3v2_version", "3")
    "m4a" -> listOf("-c:a", "aac", "-b:a", "256k")
    "flac" -> listOf("-c:a", "flac")
    else -> null
}

/** "+2" or "-1", with a real minus sign. Empty when nothing changed. */
fun toneText(tone: Int): String = if (tone > 0) "+$tone" else if (tone < 0) "\u2212${-tone}" else "0"

fun clock(seconds: Int): String {
    val rest = String.format(Locale.ROOT, "%02d", seconds % 60)
    return if (seconds < 3600) "${seconds / 60}:$rest" else String.format(Locale.ROOT, "%d:%02d:%s", seconds / 3600, seconds / 60 % 60, rest)
}
