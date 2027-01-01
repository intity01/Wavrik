package io.github.intity01.wavi.data

import android.content.ContentResolver
import android.content.ContentValues
import android.net.Uri
import android.provider.MediaStore
import androidx.core.net.toUri
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.fileName
import java.io.File
import java.io.IOException

/** Finished files live in the phone's own Music and Movies folders, so every other app can open them. */
class Library(private val resolver: ContentResolver) {

    /** Copies a finished file out. It becomes visible only when it is whole. Returns its address. */
    fun publish(file: File, title: String, kind: Kind): String {
        val sound = kind == Kind.SOUND
        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DISPLAY_NAME, "${fileName(title)}.${file.extension}")
            put(MediaStore.MediaColumns.MIME_TYPE, mimeOf(file.extension))
            put(MediaStore.MediaColumns.RELATIVE_PATH, if (sound) "Music/Wavi" else "Movies/Wavi")
            put(MediaStore.MediaColumns.IS_PENDING, 1)
        }
        val volume = MediaStore.VOLUME_EXTERNAL_PRIMARY
        val shelf = if (sound) MediaStore.Audio.Media.getContentUri(volume) else MediaStore.Video.Media.getContentUri(volume)
        val uri = resolver.insert(shelf, values) ?: throw IOException("The phone refused the new file")
        try {
            val out = resolver.openOutputStream(uri) ?: throw IOException("The new file cannot be written")
            out.use { to -> file.inputStream().use { it.copyTo(to) } }
            resolver.update(uri, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
        } catch (error: Exception) {
            resolver.delete(uri, null, null)
            throw error
        }
        return uri.toString()
    }

    fun exists(address: String): Boolean =
        address.isNotEmpty() && runCatching { resolver.openFileDescriptor(address.toUri(), "r")?.use { true } }.getOrNull() == true

    /** False when the file is still there afterwards. */
    fun delete(address: String): Boolean {
        runCatching { resolver.delete(address.toUri(), null, null) }
        return !exists(address)
    }

    /** Takes the plain name back once the old file with that name is gone. */
    fun nameAgain(address: String, title: String, extension: String) {
        val values = ContentValues().apply { put(MediaStore.MediaColumns.DISPLAY_NAME, "${fileName(title)}.$extension") }
        runCatching { resolver.update(address.toUri(), values, null, null) }
    }

    fun copy(address: String, to: Uri) {
        val out = resolver.openOutputStream(to, "wt") ?: throw IOException("The place cannot be written")
        out.use { target -> open(address).use { it.copyTo(target) } }
    }

    fun copy(address: String, to: File) = to.outputStream().use { target -> open(address).use { it.copyTo(target) } }

    fun extension(address: String): String =
        resolver.query(address.toUri(), arrayOf(MediaStore.MediaColumns.DISPLAY_NAME), null, null, null)
            ?.use { if (it.moveToFirst()) it.getString(0).substringAfterLast('.', "") else null }.orEmpty()

    fun mime(address: String): String = resolver.getType(address.toUri()) ?: "*/*"

    private fun open(address: String) = resolver.openInputStream(address.toUri()) ?: throw IOException("The file is gone")
}

private fun mimeOf(extension: String) = when (extension.lowercase()) {
    "mp3" -> "audio/mpeg"
    "m4a" -> "audio/mp4"
    "flac" -> "audio/flac"
    "webm" -> "video/webm"
    "mkv" -> "video/x-matroska"
    else -> "video/mp4"
}
