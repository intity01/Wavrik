package io.github.intity01.wavi.data

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.net.HttpURLConnection
import java.net.URI
import java.security.MessageDigest

private const val MAX_BYTES = 8 * 1024 * 1024
private const val WIDTH = 720

/** Cover pictures. Fetched once, kept small on the phone, and never allowed to grow without limit. */
class Pictures(filesDir: File) {
    private val folder = File(filesDir, "pictures").apply { mkdirs() }
    private val ready = LruCache<String, Bitmap>(40)

    fun inMemory(link: String): Bitmap? = ready.get(link)

    suspend fun get(link: String): Bitmap? = withContext(Dispatchers.IO) {
        if (!link.startsWith("https://")) return@withContext null
        ready.get(link) ?: runCatching { onDisk(link) ?: fetch(link) }.getOrNull()?.also { ready.put(link, it) }
    }

    /** Throws away every picture no row uses any more. */
    fun keepOnly(links: Collection<String>) {
        val kept = links.map { fileOf(it).name }.toSet()
        folder.listFiles { file -> file.name !in kept }?.forEach { it.delete() }
    }

    private fun onDisk(link: String): Bitmap? = fileOf(link).takeIf { it.isFile }?.let { BitmapFactory.decodeFile(it.path) }

    private fun fetch(link: String): Bitmap? {
        val connection = URI(link).toURL().openConnection() as HttpURLConnection
        connection.connectTimeout = 10_000
        connection.readTimeout = 15_000
        val bytes = try {
            if (connection.contentType?.startsWith("image/") != true) return null
            connection.inputStream.use { it.readNBytesUpTo(MAX_BYTES + 1) }
        } finally {
            connection.disconnect()
        }
        if (bytes.size > MAX_BYTES) return null
        val small = decode(bytes) ?: return null
        fileOf(link).outputStream().use { small.compress(Bitmap.CompressFormat.JPEG, 86, it) }
        return small
    }

    private fun decode(bytes: ByteArray): Bitmap? {
        val size = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size, size)
        var step = 1
        while (size.outWidth / (step * 2) >= WIDTH) step *= 2
        return BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = step })
    }

    private fun fileOf(link: String): File {
        val name = MessageDigest.getInstance("SHA-256").digest(link.toByteArray()).joinToString("") { "%02x".format(it) }
        return File(folder, "${name.take(32)}.jpg")
    }
}

private fun java.io.InputStream.readNBytesUpTo(limit: Int): ByteArray {
    val out = java.io.ByteArrayOutputStream()
    val part = ByteArray(16 * 1024)
    while (out.size() < limit) {
        val count = read(part, 0, minOf(part.size, limit - out.size()))
        if (count < 0) break
        out.write(part, 0, count)
    }
    return out.toByteArray()
}
