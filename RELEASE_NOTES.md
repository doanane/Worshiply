## What's new in 1.24.1

- **Find a song finds songs the gospel list does not know.** A song asked for by name, such as a new release, is no longer thrown away because it is missing from the built-in gospel list, and the best match is shown first.
- **Find a song tries again.** When the internet blinks for a moment, the lyrics search tries once more before giving up, so a song that exists is not reported as missing.
- **Find a song says what went wrong.** If the search could not reach the internet, it says so and asks you to try again, instead of saying no lyrics were found.
- **One more free lyrics source** (Lyrics.ovh) is asked when the other sites do not have the song.

## What's new in 1.24.0

- **NDI output.** In **Screens > Configure Screens…**, open the **Output** list and choose **New NDI** with a size from 720p to 4K. Switch Audience on and the live slide goes out as an NDI source that OBS, vMix and other computers on your network can take, live as you change slides.
- **Placeholder screens** for setting things up with no projector.
- **The word Live blinks** while the live screen is on, out for 1.5 seconds and back for 1.5 seconds.
- **The last page of Setup shows its tick-boxes in full** on laptops where the edge of the first box was cut off.

## What's new in 1.23.0

- **Control OBS from Worshiply.** In **Screens > Live Stream…**, connect to OBS Studio and start or stop streaming and recording, switch scenes, and add Worshiply to OBS in one click. Starting a stream asks you first. In OBS turn on **Tools, WebSocket Server Settings, Enable WebSocket Server** and type its password in Worshiply.
- **Scenes that follow the service.** Choose an OBS scene for songs, one for scripture and one for pictures and video, and OBS changes when the kind of thing on screen changes.
- **Live stream addresses.** Words over your camera on a transparent background, or the whole slide, for OBS, vMix, Facebook and YouTube.
- **More Bibles.** ASV, Darby, Young's Literal, Douay-Rheims and Webster come with Worshiply, and **Import a folder…** adds many Bibles at once. Bibles in the older EasyWorship format now show the right verse numbers. Bibles added with an earlier version may show wrong numbers: remove them and add them again.
- **Live is a plain switch.** It opens the screen once, closes it on the next press, and turns off by itself if the screen is closed by hand. While on, it glows light blue.
- **Sermon notes stay in the order you made them.**

## What's new in 1.22.3

- **The last page of Setup shows its tick-boxes in full.** "Open Worshiply" and "Visit the Worshiply website" sit under the finished text with room of their own, so they are not hidden or overlapped on any screen scale.
- **A clearer keyboard focus.** When you move through the app with the Tab key, the control you are on has a thicker outline that stays inside it.
- **Less motion on request.** If Windows is set to reduce motion, Worshiply's own animations stop too.

## What's new in 1.22.2

- **Drag a theme onto the schedule.** Drop a theme from the Themes tab on a song, a Bible passage or a presentation in the schedule, and it takes that look at once.
- **Easier-to-read library tabs.** The tab you are on is raised and lighter, like a folder tab, and the others are plain words.
- **Saving a picture or video as a theme adds a new theme.** Right-click a picture or video in Media, choose Copy to Theme, then New Song, Scripture or Presentation Theme. Your other themes and the pictures and videos in them stay as they are.
- **The logo fills the screen.** A logo picture now covers the whole live screen, with nothing of the song's background behind it. Fill, Fit or Stretch in Configure Screens decides how it fits.
- **AudD is gone.** The Ask AudD button, its Settings box and its error messages are removed. Searching and listening no longer use a paid service.
- **More places to find lyrics online.** When the usual sites do not have the song you typed, Worshiply also looks at NetEase, LyricsMania and Paroles.net, and shows the first one that has the words.

## What's new in 1.22.1

- **Make your own presentation.** In the presentation editor, add pictures and videos from this computer or from the Media tab, and place them anywhere on a slide: drag to move, drag the edges to resize, make them see-through, or fill the box. Text boxes and shapes work as before. **New presentation** now offers a blank presentation first.
- **Edit on a presentation opens the presentation editor**, not the song editor.
- **Sermon Notes are inside Presentations.** The separate tab is gone; open **Sermon notes** from the Presentations list.
- **Sermon notes keep the words while someone speaks without a pause** (for example a recording or video). They are saved at least every 8 seconds.
- **The live screen is only the slide.** It opens full screen with no message and no pointer. Click or tap it to go to the next slide, and press Esc to close it.

## What's new in 1.22.0

- **New name: Worshiply.** The app, the installer and the website carry the new name. Installing over a copy of Nnwom keeps your songs, schedules and settings where they are, and removes the old Nnwom program file and shortcuts.
- **Short file types.** Schedules are saved as `.wsy`, song packs as `.wss`, themes as `.wst` and messages as `.wsm`. Double-click a `.wsy` or `.wss` file to open it. Files saved by the old version (`.nnwom`, `.nnwomsongs`, `.nnwomtheme`, `.nnwom-message`) still open.
- **Lyrics as slides.** On the Online tab, two buttons beside Show switch the lyrics between the plain list and a strip of slide pictures, each numbered and labelled Verse or Chorus. Worshiply remembers your choice.
- **Commas and other punctuation are ignored** when you search online by a title or a line, so "Hello, world!" finds the same song as "hello world".
- **Shorter wording** on the Song library page in Settings.

- **Sermon Notes write themselves.** While Worshiply listens to the pastor, it keeps what is said, lists the Bible places he names ("Scriptures mentioned") and the verses he reads without naming ("Read or quoted, please check"), and, with an AI key, writes the notes as the sermon goes on. Nothing needs pressing. Copy for AI, Save as Word, Save as text, Earlier sermons and New sermon are in the new **Sermon Notes** tab. The words are kept only on this computer; they go to the AI service only when notes are being written, and "Write notes with AI" turns that off.
- **Change just the words you select.** In the presentation editor (which also holds Bible passages), select some words in the Words box and give only them a colour, size, font, bold, italic or underline, as in EasyWorship. Reset Styles takes the look off the selection, or off the whole slide when nothing is selected.
- **Screen 2 shows its own content.** Open it from **Screens > Screen 2**: it takes another monitor than the live screen. The **Main / Screen 2** switch in the Live panel chooses which screen the slides, Black, Logo and Clear buttons control, so the two screens can show different songs, verses or pictures at the same time. Choose its monitor in **Edit > Options**.
- **Alerts replace the Timer button.** The Alerts button lists ready-made church alerts (car park, nursery call, lost child, medical help, service starts soon, break, silence phones, welcome, offering, prayer, announcements, thank you, counting down). Click one and it shows on the screen. The same menu has Add simple message alert, Create/Edit alert template and the full-screen timer.
- **Live Alert Editor and Edit Alert**, as in EasyWorship: a nursery call in the corner of the screen, and message alerts you can add, change or delete. Each has a font, colour, bold, italic, underline, shadow and outline, a Tokens menu, Display Method (Static, Scrolling, Scrolling when needed), Text Alignment, Display Count (1 to 9, Until I Remove, Until Token Expiration) and a Token Name that starts as cdtimer.
- **Edit > Options** is laid out like EasyWorship's: Main Output with General, Song, Scripture and Alerts tabs, an Advanced page, a small preview with Preview Output, and OK and Cancel. It sets the screen margins, the monitor, how pictures fill the screen, lines on a slide, verse numbers, where the reference goes, one verse a slide, the alert looks, and opening the live screen when Worshiply starts.
- **Live opens the screen full size with one click.** No more double-clicking. It opens on the projector monitor when there is one, otherwise on the main screen. Press Esc on it, or Live again, to close it.
- **Pictures and videos fill the whole screen.** The black bars around a picture are gone. In **Screens > Configure Screens** you can choose Fill (the default), Fit or Stretch.
- **Screens > Configure Screens** (Ctrl+Alt+1), set out like ProPresenter: your monitors and their sizes, which one is the live screen, the shape (fill the monitor, 16:9, 16:10 or 4:3), the screen colour, Identify Screens and Test Patterns (colour bars, a grid with the screen size, white).
- **Search the Media tab, and sort it.** A search box finds pictures and videos by name, with an item count below, and the Title and File Name headings sort A to Z or Z to A.

## Also in 1.21.1

- **The Live button** has a light blue background and its word flashes while the live screen is open.
- **Scripture looks like a printed Bible.** Each verse leads with its number set high (¹² And it came to pass…), and "the LORD , that" no longer has a stray space before the comma.
- **Resize a text box from any side.** The song, presentation and theme editors have handles on all eight edges and corners, and yellow guide lines show when the box meets the middle or an edge of the slide. Hold Alt to move freely.
- **The phone Bible box suggests the book.** Type "phil" and the rest of the name shows in grey; press Space to accept it and carry on with the chapter and verse, for example "Philippians 4:13". Tap a name below the box to choose another.
- **Phone slides no longer overlap.** A long slide scrolls in its own area, above the Next preview and the buttons.
- **The phone remote no longer stays blank** when a browser blocks its storage, and if it cannot start it now says so on the screen.
- **Say a book and chapter and the chapter opens.** "Philippians chapter four", even said badly, opens the Bible tab on that chapter with verse 1 chosen. Nothing goes on the screen until you press Show.
- **A theme editor with a Master slide.** A toolbar for font, size, colour, bold, italic, shadow, outline and alignment, a big slide to drag the words on, and a side panel for the background. Scripture themes show "Genesis 1:1-2 (KJV)".
- **OK, Apply and Cancel** in the song, presentation and theme editors. Apply saves and stays; OK saves and closes.
- **Right-click menus** in the Bible table, the Themes list (with Import and Export Theme File) and the schedule (Add Item, Duplicate, Auto-Expand Items When Dragging, View).
- A Bible passage keeps its scripture theme when you edit it, and its schedule thumbnail shows the words.
- Listen is always off when Worshiply starts, and the button is blue.

## Also in 1.21.0

- **Say a Bible place and it is offered.** Turn on Listen in the Bible tab (or Settings > Listening), then say "Exodus chapter 5 verse 2", "John 316" or just "Psalm 23". A small box offers Show or Preview; a book said badly is still understood, and a quoted line of scripture lists the matching verses. Settings can show a named place at once instead.
- **Your Bibles are found for you.** The first time Worshiply starts it looks in EasyWorship's folders, Downloads, Documents and Desktop and adds every EasyWorship `.ewb` Bible it can read. "Find on this computer" in the Bibles window does it again. Adding many Bibles is now fast, and no longer leaves the Bible tab empty until you change tabs.
- **A Bible table like EasyWorship's.** Pull the column edges to make them wider, click Reference or Scripture to sort either way.
- **Themes in three lists:** Song, Scripture and Presentation, each with its own default theme, a search box, and sorting by title or date.
- **Right-click a picture or video in Media:** Copy to Theme > Song Theme, Scripture Theme or Presentation Theme.
- The Twi Bible is named TK, Twerɛ Kronkron.

## Also in 1.20.0

- **More Bibles.** Choose More available in the Bible list to download Twi, Ewe, Dagbani and Hausa Bibles, or import your own file (Beblia or Zefania XML, JSON, or text). Ghanaian letters are kept.
- **Press V to show a verse.** Type `jn 3 16` and press Enter. Shift+Enter previews it, Ctrl+Enter schedules it.
- **Bible on the phone remote.** A new Bible tab.
- **Drag a verse into the schedule**, then drag a picture or video onto it for a background.
- **Scripture theme.** Right-click a theme and choose Use for scripture. Themes can be sorted by name or newest.
- **Crisper text** over pictures: the soft dark halo around the words is tighter.

## Also in 1.19.0

- **The Bible.** A new Bible tab with the King James Version and the Bible in Basic English. Type a reference like john 3:16 or psalm 23, or search by words. Press Show, or add it to the schedule.
- **Use this schedule again today.** In the File menu. Copies last week's schedule to a fresh one.
- **Gospel Ghana.** Its website now refuses programs, so Worshiply skips it quietly and the lyrics download says so.
- Shorter wording in Settings and the update box.

## Also in 1.18.4

- **A much smaller download.** The speech model for offline listening (about 145 MB) is no longer inside the installer. Download it once from Settings > Listening, with a progress bar. Until then Listen uses Edge speech, which needs internet. Everything else, including the 968 songs, is still included.

## Also in 1.18.3


- **Drag a picture or video onto a song in the schedule** and it becomes that song's background, as in EasyWorship. Drop it between songs to add it to the schedule instead.
- **Pick files from your own folders.** The logo box in Settings opens the file explorer, and Media has an Import button. No need to add pictures to Media first.
- **Search the settings.** Type in the box at the top of Settings and every matching setting is listed, from all pages.
- **Fixed:** the Themes and Presentations pictures overlapped each other.
- The new-version box now appears reliably when Worshiply opens.

## Also in 1.18.2


- **Save the schedule automatically.** A new switch in Settings, under General. On: the schedule is saved a moment after each change and when the window closes. Off: nothing is saved until you press Save.
- **Settings like ProPresenter's.** Coloured icons, a search box, and pages for General, Updates, Slides, Listening, Automatic slides, Network, Media, Song library and Integrations. The phone remote PIN can be changed in Network.
- **Help menu.** Getting Started, Check for Updates and About Worshiply. Options is now in the Edit menu, and the Live menu names match EasyWorship.

## Also in 1.18.1


- **968 gospel songs come with Worshiply.** A new laptop starts with a full library, no download needed. Songs your church already has are left alone.
- **Twi songs in search.** When you type a title, Worshiply also looks in Gospel Ghana (ghospel.org), so Akan songs are found with their Twi words. The English lines printed under them are left out.
- **A new Settings window.** Sections on the left, one page on the right, and Save and Cancel always in view. Drag any box by its title to move it.
- **Update notices.** When a newer Worshiply is out, a box offers Install Update, Remind Me Later or Skip This Version. It can be turned off in Settings, under Updates.

## Fixed

- **Download lyrics** now shows how far it has got, how many songs it added, and how many have no lyrics online yet. It also downloads the Gospel Ghana songs.
- Boxes such as Settings open in the middle of the screen again.
