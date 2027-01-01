package io.github.intity01.wavi.engine

import org.json.JSONObject
import java.io.File
import java.security.MessageDigest

private const val FRESH = 30 * 60 * 1000L

/** What the engine just said about a link, kept for a short while so that Download need not ask the site again. */
class Readings(private val folder: File) {
    fun keep(link: String, json: String) {
        if (JSONObject(json).has("entries")) return
        runCatching {
            folder.mkdirs()
            folder.listFiles()?.filter(::isOld)?.forEach { it.delete() }
            fileOf(link).writeText(json)
        }
    }

    fun fresh(link: String): File? = fileOf(link).takeIf { it.exists() && !isOld(it) }

    private fun isOld(file: File) = System.currentTimeMillis() - file.lastModified() > FRESH

    private fun fileOf(link: String) =
        File(folder, MessageDigest.getInstance("SHA-256").digest(link.toByteArray()).joinToString("") { "%02x".format(it) })
}
