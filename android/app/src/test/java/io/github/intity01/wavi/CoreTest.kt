package io.github.intity01.wavi

import io.github.intity01.wavi.core.*
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CoreTest {
    @Test fun neverOffersMoreThanTheClipHas() {
        assertEquals(listOf("240p"), videoFormats(240))
        assertEquals(listOf("540p", "480p"), videoFormats(540))
        assertEquals(listOf("1080p", "720p", "480p"), videoFormats(2160))
        assertEquals(listOf("1080p", "720p", "480p"), videoFormats(0))
        val tall = """{"title":"T","extractor_key":"TikTok","formats":[{"vcodec":"h264","width":720,"height":1280},{"vcodec":"none"}]}"""
        assertEquals(720, readClip("https://v/1", tall).lines)
    }

    @Test fun asksYouTubeAnotherWayOnlyWhenThatCanHelp() {
        for (link in listOf("https://youtu.be/a", "https://m.youtube.com/watch?v=a", "https://music.youtube.com/watch?v=a")) assertTrue(link, isYouTube(link))
        for (link in listOf("https://notyoutube.com/a", "https://vimeo.com/?x=youtu.be")) assertFalse(link, isYouTube(link))
        assertTrue(isWorthAnotherWay(Why.SIGN_IN) && isWorthAnotherWay(Why.LIMITED) && isWorthAnotherWay(Why.OTHER))
        assertFalse(isWorthAnotherWay(Why.GONE) || isWorthAnotherWay(Why.OFFLINE))
    }

    @Test fun findsALinkInsideSharedWords() {
        assertEquals("https://youtu.be/abc?si=1", findLink("ดูนี่สิ https://youtu.be/abc?si=1 สนุกมาก"))
        assertEquals("https://vimeo.com/1", findLink("Look (at this) https://vimeo.com/1."))
        assertEquals("https://youtu.be/abc", findLink(" youtu.be/abc "))
        assertEquals("https://a.com/x_(live)", findLink("https://a.com/x_(live)"))
    }

    @Test fun refusesWhatIsNotAPlainWebLink() {
        for (text in listOf("", "rain", "file:///sdcard/a.mp3", "https://user:pass@a.com/x", "--exec rm", "javascript:alert(1)")) assertNull(text, findLink(text))
    }

    @Test fun aSiteNameInsideAnotherNameDoesNotCount() {
        assertEquals("Instagram", signInSite("https://www.instagram.com/p/1")?.name)
        assertNull(signInSite("https://notinstagram.com/p/1"))
        assertNull(signInSite("https://evil.com/?x=instagram.com"))
        assertNull(signInSite("https://youtube.com/watch?v=1"))
    }

    private fun info(vararg pairs: Pair<String, Any?>) = JSONObject().apply { pairs.forEach { (k, v) -> put(k, v ?: JSONObject.NULL) } }

    @Test fun namesAClipAfterItsCaptionWhenTheSiteHasNoTitle() {
        val post = info("title" to "Video by clay.room", "extractor_key" to "Instagram", "id" to "X1", "description" to "#mud\nThrowing a tall pot #clay #pot\nmore")
        assertEquals("Throwing a tall pot", clipTitle(post))
        assertEquals("clay X1", clipTitle(info("title" to null, "channel" to "clay", "id" to "X1", "description" to null)))
        assertEquals("Video by me", clipTitle(info("title" to "Video by me", "extractor_key" to "Youtube")))
    }

    @Test fun cuttingKeepsThaiMarksAndEmojiWhole() {
        assertEquals("ที่", shorten("ที่ที่ที่", 4))
        assertEquals("ab", shorten("ab\uD83D\uDE00cd", 3))
    }

    @Test fun fileNamesAreSafe() {
        assertEquals("AC DC live", fileName("AC/DC: live?"))
        assertEquals("Wavi", fileName("///"))
        assertEquals("hidden", fileName("..hidden"))
    }

    @Test fun tellsCausesApart() {
        assertEquals(Why.LIMITED, causeOf("ERROR: [youtube] a: Sign in to confirm you're not a bot"))
        assertEquals(Why.SIGN_IN, causeOf("ERROR: [Instagram] a: login required"))
        assertEquals(Why.OFFLINE, causeOf("ERROR: <urlopen error [Errno 7] No address associated with hostname>"))
        assertEquals(Why.GONE, causeOf("WARNING: log in for more\nERROR: [x] Video unavailable"))
        assertEquals(Why.GONE, causeOf("ERROR: https://a.com/login/drm HTTP Error 404: Not Found"))
        assertEquals(Why.OTHER, causeOf(""))
    }

    @Test fun theBarNeverGoesBack() {
        val bar = Progress(twoParts = true)
        bar.read("[download] Destination: a.f1.mp4")
        assertTrue(bar.read("[download]  50.0% of ~ 10.00MiB at 1.00MiB/s ETA 01:05 (frag 3/9)"))
        assertEquals(45f, bar.percent, .01f); assertEquals(65, bar.left)
        bar.read("[download] 100% of 10.00MiB"); bar.read("[download] Destination: a.f2.m4a"); bar.read("[download]   0.0% of 1MiB ETA Unknown")
        assertEquals(90f, bar.percent, .01f)
        bar.read("[download] 100% of 1MiB"); assertEquals(99f, bar.percent, .01f)
        assertFalse(bar.read("[Merger] Merging"))
    }

    @Test fun readsOneClipAndAPlaylist() {
        val one = readClip("https://v/1", """{"title":"Rain","extractor_key":"Youtube","duration":12.7,"uploader":"Me","thumbnail":"http://i/x.jpg","formats":[{"vcodec":"avc1"},{"vcodec":"none"}]}""")
        assertEquals(Clip("https://v/1", "Rain", "Me", "YouTube", 12, "https://i/x.jpg", false), one)
        val list = readClip("https://s/set", """{"title":"Set","extractor_key":"SoundcloudSet","entries":[{"_type":"url","url":"https://s/a","title":"A"},null,{"_type":"url","url":"https://s/b","title":"B","duration":null}]}""")
        assertTrue(list.soundOnly)
        assertEquals(listOf("https://s/a", "https://s/b"), list.songs.map { it.link })
    }

    @Test fun clipsInsideOnePostKeepTheirPlace() {
        val post = readClip("https://ig/p/1", """{"title":"Post by a","description":"Trip","extractor_key":"Instagram","id":"1","entries":[{"id":"a","title":"Video 1","ie_key":"Instagram","url":"https://cdn/1.mp4"},{"id":"b","title":"Video 2","ie_key":"Instagram"}]}""")
        assertEquals(listOf(1, 2), post.songs.map { it.place })
        assertTrue(post.songs.all { it.link == "https://ig/p/1" })
        assertEquals(listOf("Trip 1", "Trip 2"), post.songs.map { it.title })
    }

    @Test fun theListSurvivesAndHalfDoneRowsCanBeResumed() {
        val rows = listOf(Item(1, "https://a", "ฝน", stage = Stage.LOAD, percent = 40f), Item(2, "https://b", "B", stage = Stage.OK, file = "content://x"))
        val back = itemsFromJson(itemsToJson(rows))
        assertEquals(Stage.STOP, back[0].stage); assertEquals(rows[1], back[1])
        assertEquals(1, itemsFromJson("""{"items":[{"id":1},{"id":2,"title":"t","kind":"VIDEO","stage":"OK"}]}""").size)
    }

    @Test fun keyAndSpeedStayApart() {
        assertEquals("rubberband=tempo=1.2500:pitch=1.000000:pitchq=quality", soundFilter(0, 125))
        assertEquals("rubberband=tempo=1.0000:pitch=2.000000:pitchq=quality", soundFilter(12, 100))
        assertEquals("\u22122", toneText(-2)); assertEquals("1:01:05", clock(3665)); assertEquals("0:07", clock(7))
    }

    @Test fun cookieLinesCannotBeBroken() {
        val text = cookieFile("instagram.com", "a=1; b=x=y; bad=1\n.evil.com\tTRUE; =z")
        assertEquals(listOf(".instagram.com\tTRUE\t/\tTRUE\t0\ta\t1", ".instagram.com\tTRUE\t/\tTRUE\t0\tb\tx=y"), text.trim().lines().drop(1))
    }
}
