package io.github.intity01.wavi.ui

import io.github.intity01.wavi.core.Why

/** Every word on screen. One language at a time, never mixed. */
class Words(val thai: Boolean) {
    private fun say(en: String, th: String) = if (thai) th else en

    val all = say("All", "ทั้งหมด")
    val sound = say("Sound", "เสียง")
    val video = say("Video", "วิดีโอ")
    val paste = say("Paste", "วาง")
    val next = say("Next", "ต่อไป")
    val clear = say("Clear", "ล้าง")
    val field = say("Paste a link, or search", "วางลิงก์ หรือค้นหา")
    val settings = say("Settings", "ตั้งค่า")
    val back = say("Back", "กลับ")
    val close = say("Close", "ปิด")
    val cancel = say("Cancel", "ยกเลิก")
    val undo = say("Undo", "เลิกทำ")
    val open = say("Open", "เปิด")
    fun menuOf(title: String) = say("Menu for $title", "เมนูของ $title")
    fun stopOf(title: String) = say("Stop $title", "หยุดโหลด $title")

    val emptyTitle = say("No files yet", "ยังไม่มีไฟล์")
    val emptyBody = say(
        "Copy a link in another app, then tap Paste. You can also tap Share there and pick Wavi.",
        "คัดลอกลิงก์จากแอปอื่น แล้วแตะ วาง หรือกดแชร์ในแอปนั้นแล้วเลือก Wavi",
    )
    val none = say("No file matches", "ไม่พบไฟล์ที่ค้นหา")
    val noLink = say("There is no link to paste. Copy one first", "ยังไม่มีลิงก์ให้วาง คัดลอกลิงก์ก่อน")
    val noLinkShared = say("There is no link in what was shared", "สิ่งที่แชร์มาไม่มีลิงก์")
    val whichSites = say("See which sites work", "ดูเว็บที่ใช้ได้")
    val sitesTitle = say("Sites that work", "เว็บที่ใช้ได้")
    val sitesMore = say(
        "And more than 1,600 others. If a site is not listed, paste the link and Wavi will check it.",
        "และอีกกว่า 1,600 เว็บ ถ้าไม่เห็นในรายการ วางลิงก์แล้ว Wavi จะเช็กให้",
    )

    val reading = say("Reading the link", "กำลังอ่านลิงก์")
    val firstTime = say("The first time takes a little longer", "ครั้งแรกใช้เวลานานกว่าปกติเล็กน้อย")
    val queue = say("Waiting in line", "รอคิว")
    val waitWifi = say("Waiting for Wi-Fi", "รอต่อ Wi-Fi")
    val starting = say("Getting ready", "กำลังเตรียมโหลด")
    fun left(seconds: Int) = when {
        seconds < 60 -> say("about $seconds s left", "เหลือราว $seconds วินาที")
        else -> say("about ${(seconds + 30) / 60} min left", "เหลือราว ${(seconds + 30) / 60} นาที")
    }
    val making = say("Making the new file", "กำลังทำไฟล์ใหม่")
    val stopped = say("Stopped", "หยุดไว้")
    val stop = say("Stop", "หยุด")
    val resume = say("Resume", "โหลดต่อ")
    val retry = say("Try again", "ลองใหม่")
    val signIn = say("Sign in", "ล็อกอิน")
    val onlySound = say("This link has sound only", "ลิงก์นี้มีแต่เสียง")
    val placeSound = say("Saves to Music › Wavi", "เก็บไว้ที่ Music › Wavi")
    val placeVideo = say("Saves to Movies › Wavi", "เก็บไว้ที่ Movies › Wavi")
    val download = say("Download", "โหลด")
    fun downloadMany(n: Int) = say("Download $n", "โหลด $n ไฟล์")
    fun started(n: Int) = if (n == 1) say("Download started", "เริ่มโหลดแล้ว") else say("Downloading $n files", "เริ่มโหลด $n ไฟล์")
    fun done(title: String) = say("Done: $title", "เสร็จแล้ว: $title")
    fun formatNote(format: String, sharpest: Boolean) = when (format) {
        "MP3" -> say("Plays everywhere", "เปิดได้ทุกที่")
        "M4A" -> say("Smaller file", "ไฟล์เล็กกว่า")
        "FLAC" -> say("Largest file", "ไฟล์ใหญ่สุด")
        else -> if (sharpest) say("Sharpest", "ชัดสุด") else if (format == "720p") say("Good on a phone", "พอดีกับมือถือ") else say("Smallest file", "ไฟล์เล็กสุด")
    }

    fun why(why: Why, site: String) = when (why) {
        Why.SIGN_IN -> say("This clip is private or needs a sign-in", "คลิปนี้ตั้งเป็นส่วนตัว หรือต้องล็อกอินก่อน")
        Why.OFFLINE -> say("No answer from the site. Check the internet", "ติดต่อเว็บไม่ได้ เช็กอินเทอร์เน็ตก่อน")
        Why.LIMITED -> say("${named(site)} is limiting downloads. Wait, then try again", "เว็บจำกัดการโหลดอยู่ รอสักครู่แล้วลองใหม่")
        Why.GONE -> say("This clip was removed or closed", "คลิปนี้ถูกลบหรือปิดไปแล้ว")
        Why.COUNTRY -> say("This clip is not open to your country", "คลิปนี้เปิดให้ดูเฉพาะบางประเทศ")
        Why.NOT_YET -> say("This clip is not out yet", "คลิปนี้ยังไม่เริ่มฉาย")
        Why.UNSUPPORTED -> say("Wavi does not know this site", "Wavi ยังไม่รู้จักเว็บนี้")
        Why.NO_CLIP -> say("There is no clip on this page", "หน้านี้ไม่มีคลิปหรือเสียง")
        Why.CHANGED -> say("The site changed. Wavi needs an update", "เว็บนี้เปลี่ยนไป ต้องอัปเดต Wavi ก่อน")
        Why.SPACE -> say("Not enough space on this phone", "พื้นที่ในเครื่องไม่พอ")
        Why.DRM -> say("The site locks this file, so it cannot be downloaded", "เว็บล็อกไฟล์นี้ไว้ จึงโหลดไม่ได้")
        Why.FORMAT -> say("This file type is not available here", "ไม่มีไฟล์ชนิดนี้ ลองเลือกชนิดอื่น")
        Why.NONE, Why.OTHER -> say("It did not work. Try again", "ทำไม่สำเร็จ ลองใหม่อีกครั้ง")
    }

    private fun named(site: String) = site.ifEmpty { "The site" }

    val play = say("Play", "เล่น")
    val pause = say("Pause", "หยุดเล่น")
    val position = say("Position", "ตำแหน่งที่เล่น")
    val share = say("Share", "แชร์")
    val saveCopy = say("Save a copy", "เก็บสำเนา")
    val savedCopy = say("Copy saved", "เก็บสำเนาแล้ว")
    val tool = say("Key and speed", "ปรับคีย์และความเร็ว")
    val edit = say("Name and artist", "ชื่อและศิลปิน")
    val fileGone = say("The file is no longer on this phone", "ไฟล์นี้ไม่อยู่ในมือถือแล้ว")
    val remove = say("Remove from list", "เอาออกจากรายการ")
    val removed = say("Removed from the list. The file is still on this phone", "เอาออกจากรายการแล้ว ไฟล์ยังอยู่ในมือถือ")
    val removedPart = say("Removed from the list", "เอาออกจากรายการแล้ว")
    val delete = say("Delete file", "ลบไฟล์")
    val askDelete = say("Delete this file?", "ลบไฟล์นี้ไหม")
    val askDeleteBody = say("It is deleted from this phone. This cannot be undone.", "ไฟล์จะหายจากมือถือเครื่องนี้ และเอาคืนไม่ได้")
    val deleted = say("File deleted", "ลบไฟล์แล้ว")
    val notDeleted = say("The file could not be deleted", "ลบไฟล์ไม่สำเร็จ")
    val name = say("Name", "ชื่อ")
    val artist = say("Artist", "ศิลปิน")
    val save = say("Save", "บันทึก")
    val saved = say("Saved", "บันทึกแล้ว")
    val notSaved = say("It could not be saved. The old file is unchanged", "บันทึกไม่สำเร็จ ไฟล์เดิมยังอยู่เหมือนเดิม")

    val key = say("Key", "คีย์")
    val speed = say("Speed", "ความเร็ว")
    val original = say("Original", "ค่าเดิม")
    val lower = say("Lower the key", "ลดคีย์")
    val higher = say("Raise the key", "เพิ่มคีย์")
    val slower = say("Slower", "ช้าลง")
    val faster = say("Faster", "เร็วขึ้น")
    val listen = say("Listen to 25 seconds", "ลองฟัง 25 วินาที")
    val stopListen = say("Stop listening", "หยุดฟัง")
    val putBack = say("Put back to the original", "คืนค่าเดิม")
    val make = say("Make new file", "ทำไฟล์ใหม่")
    val makeNote = say("The original file stays as it is.", "ไฟล์เดิมยังอยู่เหมือนเดิม")

    fun signInTo(site: String) = say("Sign in to $site", "ล็อกอิน $site")
    val signInBody = say("Your password goes to the site. The sign-in stays on this phone.", "รหัสผ่านส่งให้เว็บนั้นโดยตรง การล็อกอินเก็บไว้ในมือถือเครื่องนี้")
    val signInDone = say("I’m signed in", "ล็อกอินเสร็จแล้ว")
    val saveAs = say("Download as", "โหลดเป็น")
    val wifi = say("Only on Wi-Fi", "โหลดเฉพาะตอนต่อ Wi-Fi")
    val look = say("Colours", "สี")
    val lookSystem = say("Same as phone", "ตามเครื่อง")
    val light = say("Light", "สว่าง")
    val dark = say("Dark", "มืด")
    val language = say("Language", "ภาษา")
    val accounts = say("Signed-in sites", "เว็บที่ล็อกอินไว้")
    val noAccounts = say("None. Wavi asks only when a clip needs it.", "ยังไม่มี Wavi จะถามเฉพาะคลิปที่ต้องล็อกอิน")
    val signOut = say("Sign out", "ออกจากระบบ")
    fun askSignOut(site: String) = say("Sign out of $site?", "ออกจากระบบ $site ไหม")
    val askSignOutBody = say("The sign-in is deleted from this phone.", "ข้อมูลล็อกอินจะถูกลบจากมือถือเครื่องนี้")
    val version = say("Version", "เวอร์ชัน")
    fun noteMany(n: Int) = say("$n files downloading", "กำลังโหลด $n ไฟล์")
    val noteChannel = say("Downloads", "การโหลด")
}

private val english = Words(thai = false)
private val thaiWords = Words(thai = true)

fun wordsFor(thai: Boolean) = if (thai) thaiWords else english
