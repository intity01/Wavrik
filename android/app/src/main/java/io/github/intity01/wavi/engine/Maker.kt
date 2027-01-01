package io.github.intity01.wavi.engine

import android.content.Context
import com.yausername.youtubedl_android.YoutubeDL
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.Why
import io.github.intity01.wavi.core.codecFor
import io.github.intity01.wavi.core.soundFilter
import io.github.intity01.wavi.data.Library
import java.io.File
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.TimeUnit

/** Makes new sound files with FFmpeg. The file it starts from is never changed in place. */
class Maker(private val context: Context, private val engine: Engine, private val library: Library) {
    private val running = ConcurrentHashMap<Long, Process>()

    /** A new file in another key or speed. Returns where it is. */
    fun remake(item: Item, onPercent: (Float) -> Unit): String = inFolder(item.id) { folder ->
        val from = bring(item.source, folder)
        val codec = codecFor(from.extension) ?: throw LoadFailed(Why.FORMAT)
        val to = File(folder, "new.${from.extension}")
        val steps = listOf("-i", from.path, "-map", "0:a:0", "-map_metadata", "0", "-af", soundFilter(item.tone, item.speed)) +
            codec + tags(item.title, item.by) + to.path
        ffmpeg(item.id, steps, item.seconds, onPercent)
        library.publish(to, item.title, Kind.SOUND)
    }

    /** The same file under a new name and artist. The old one goes only after the new one is safe. */
    fun rename(item: Item, title: String, by: String): String = inFolder(-item.id) { folder ->
        val from = bring(item.file, folder)
        val to = File(folder, "new.${from.extension}")
        val steps = listOf("-i", from.path, "-map", "0", "-c", "copy", "-map_metadata", "0") + tags(title, by) + to.path
        ffmpeg(-item.id, steps, 0) {}
        library.publish(to, title, item.kind).also {
            library.delete(item.file)
            library.nameAgain(it, title, to.extension)
        }
    }

    /** Writes the cleaned-up name into a fresh download. Without it, music apps show the site's own name for the clip. */
    fun nameInside(id: Long, file: File, title: String): File {
        val to = File(file.parentFile, "named.${file.extension}")
        val steps = listOf("-i", file.path, "-map", "0", "-c", "copy", "-map_metadata", "0", "-metadata", "title=$title", to.path)
        return try {
            ffmpeg(-id, steps, 0) {}
            to
        } catch (_: LoadFailed) {
            file // The clip itself is fine; only the name inside it stays as the site wrote it.
        }
    }

    fun stop(id: Long) {
        running.remove(id)?.destroy()
    }

    private fun tags(title: String, by: String) = listOf("-metadata", "title=$title", "-metadata", "artist=$by")

    private fun bring(address: String, folder: File): File {
        val file = File(folder, "old.${library.extension(address).ifEmpty { "mp3" }}")
        runCatching { library.copy(address, file) }.onFailure { throw LoadFailed(Why.GONE) }
        return file
    }

    private fun <T> inFolder(id: Long, work: (File) -> T): T {
        engine.prepare()
        val folder = File(context.cacheDir, "make/$id").apply { deleteRecursively(); mkdirs() }
        try {
            return work(folder)
        } finally {
            folder.deleteRecursively()
        }
    }

    private fun ffmpeg(id: Long, steps: List<String>, seconds: Int, onPercent: (Float) -> Unit) {
        val libs = context.applicationInfo.nativeLibraryDir
        val packages = File(context.noBackupFilesDir, "${YoutubeDL.baseName}/packages")
        val command = listOf("$libs/libffmpeg.so", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-progress", "pipe:1") + steps
        val builder = ProcessBuilder(command).redirectErrorStream(true)
        builder.environment()["LD_LIBRARY_PATH"] = "$packages/python/usr/lib:$packages/ffmpeg/usr/lib"
        builder.environment()["TMPDIR"] = context.cacheDir.path
        val process = builder.start()
        running[id] = process
        try {
            process.inputStream.bufferedReader().forEachLine { line ->
                val done = line.removePrefix("out_time_us=").takeIf { it != line }?.toLongOrNull() ?: return@forEachLine
                if (seconds > 0) onPercent((done / 10_000f / seconds).coerceIn(0f, 99f))
            }
            process.waitFor(30, TimeUnit.SECONDS)
            if (!running.containsKey(id)) throw Stopped()
            if (process.exitValue() != 0) throw LoadFailed(if (context.cacheDir.usableSpace < 50L * 1024 * 1024) Why.SPACE else Why.OTHER)
        } finally {
            running.remove(id)
            process.destroy()
        }
    }
}
