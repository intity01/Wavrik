package io.github.intity01.wavi.core

import org.json.JSONArray
import org.json.JSONObject

private const val VERSION = 1

fun itemsToJson(items: List<Item>): String =
    JSONObject().put("version", VERSION).put("items", JSONArray(items.map(::toJson))).toString()

/** A row that cannot be read is left out; the others stay. A load cut short by closing the app can be resumed. */
fun itemsFromJson(text: String): List<Item> {
    val rows = JSONObject(text).getJSONArray("items")
    return (0 until rows.length()).mapNotNull { runCatching { fromJson(rows.getJSONObject(it)) }.getOrNull() }.distinctBy { it.id }
}

private fun toJson(item: Item) = JSONObject()
    .put("id", item.id).put("link", item.link).put("title", item.title).put("by", item.by).put("site", item.site)
    .put("kind", item.kind.name).put("format", item.format).put("seconds", item.seconds).put("stage", item.stage.name)
    .put("why", item.why.name).put("percent", item.percent.toDouble()).put("file", item.file).put("picture", item.picture)
    .put("place", item.place).put("source", item.source).put("tone", item.tone).put("speed", item.speed)

private fun fromJson(row: JSONObject): Item {
    val stage = Stage.valueOf(row.getString("stage"))
    return Item(
        id = row.getLong("id"), link = row.text("link"), title = row.getString("title"), by = row.text("by"), site = row.text("site"),
        kind = Kind.valueOf(row.getString("kind")), format = row.text("format"), seconds = row.optInt("seconds"),
        stage = if (stage == Stage.LOAD || stage == Stage.WORK || stage == Stage.QUEUE) Stage.STOP else stage,
        why = runCatching { Why.valueOf(row.text("why")) }.getOrDefault(Why.NONE), percent = row.optDouble("percent", 0.0).toFloat(),
        file = row.text("file"), picture = row.text("picture"), place = row.optInt("place"), source = row.text("source"),
        tone = row.optInt("tone"), speed = row.optInt("speed", 100),
    )
}
