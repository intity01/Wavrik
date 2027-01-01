package io.github.intity01.wavi.data

import android.util.AtomicFile
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Stage
import io.github.intity01.wavi.core.itemsFromJson
import io.github.intity01.wavi.core.itemsToJson
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import java.io.File
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicLong

/** The list, newest first. Every change that matters is written to disk in order, on one thread. */
class Items(private val folder: File) {
    private val file = AtomicFile(File(folder, "items.json"))
    private val writer = Executors.newSingleThreadExecutor()
    private val rows = MutableStateFlow(load())
    private val lastId = AtomicLong(maxOf(System.currentTimeMillis(), rows.value.maxOfOrNull { it.id } ?: 0))
    val all: StateFlow<List<Item>> = rows

    fun newId(): Long = lastId.incrementAndGet()

    fun find(id: Long): Item? = rows.value.firstOrNull { it.id == id }

    fun add(items: List<Item>) = save { items + it }

    fun remove(id: Long) = save { list -> list.filterNot { it.id == id } }

    /** Puts a removed row back where it was, or at the top when the list got shorter. */
    fun putBack(item: Item, place: Int) = save { list ->
        if (list.any { it.id == item.id }) list else list.toMutableList().apply { add(place.coerceIn(0, size), item) }
    }

    fun change(id: Long, edit: (Item) -> Item) = save { list -> list.map { if (it.id == id) edit(it) else it } }

    /** Moves the bar without writing to disk. */
    fun progress(id: Long, percent: Float, left: Int) = rows.update { list ->
        list.map { if (it.id == id && (it.stage == Stage.LOAD || it.stage == Stage.WORK)) it.copy(percent = percent, left = left) else it }
    }

    private fun save(edit: (List<Item>) -> List<Item>) {
        rows.update(edit)
        writer.execute { write(itemsToJson(rows.value)) }
    }

    private fun write(text: String) {
        val out = runCatching { file.startWrite() }.getOrNull() ?: return
        runCatching { out.write(text.toByteArray()) }.onSuccess { file.finishWrite(out) }.onFailure { file.failWrite(out) }
    }

    private fun load(): List<Item> {
        val bytes = runCatching { file.readFully() }.getOrNull() ?: return emptyList()
        return runCatching { itemsFromJson(String(bytes)) }.getOrElse {
            runCatching { File(folder, "items.broken.json").writeBytes(bytes) } // Kept, in case it can be rescued.
            emptyList()
        }
    }
}
