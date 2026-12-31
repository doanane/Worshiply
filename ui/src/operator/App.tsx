import { useEffect, useRef, useState } from "react";
import { AudioProvider, useAudio } from "./audio";
import { UiProvider, useUi } from "./uiState";
import { DialogProvider, useDialogs } from "./dialogState";
import { useImporting } from "./importing";
import { MessageEditor } from "./MessageEditor";
import { ScheduleFilesProvider, useScheduleFiles } from "./ScheduleFiles";
import { Tour } from "./Tour";
import { ScreensDialog } from "./ScreensDialog";
import { SettingsDialog } from "./SettingsDialog";
import { UpdatesProvider } from "./Updates";
import { BiblesDialog } from "./BiblesDialog";
import { ScriptureListener } from "./ScriptureListener";
import { VerseDialog } from "./VerseDialog";
import { OptionsDialog } from "./OptionsDialog";
import { AlertsDialog, SimpleAlertDialog } from "./AlertsDialog";
import { CountdownDialog, HelpDialog, LogDialog, RemoteDialog, VideoHelpDialog } from "./SmallDialogs";
import { StreamDialog } from "./StreamDialog";
import { SongEditor } from "./SongEditor";
import { ThemeEditor } from "./ThemeEditor";
import type { ThemeRow } from "./types";
import { guardFileDrops } from "./dnd";
import { Live } from "./Live";
import { MenuBar } from "./MenuBar";
import { MenuProvider } from "./Menu";
import { Preview } from "./Preview";
import { useProjector } from "./projector";
import { Resources, type TabName } from "./Resources";
import { Schedule } from "./Schedule";
import { useLetterKeys, useShortcuts } from "./shortcuts";
import { OperatorProvider, useOp } from "./store";
import { ToastProvider } from "./Toast";
import { Toolbar } from "./Toolbar";
import { LayoutProvider, Workspace } from "./Workspace";

function Screen() {
  const op = useOp();
  const ui = useUi();
  const { tab, setTab } = ui;
  const audio = useAudio();
  const dialogs = useDialogs();
  const projector = useProjector();
  // Opened by itself once, when Worshiply starts and the church asked for it.
  const started = useRef(false);
  useEffect(() => {
    if (started.current || !op.settings) return;
    started.current = true;
    // Only when no screen is open yet: reloading this page must not close one.
    if (op.settings.startup_live) {
      void fetch("/api/output/status")
        .then((r) => r.json() as Promise<{ open: boolean }>)
        .then((status) => (status.open ? undefined : projector.toggle()))
        .catch(() => {});
    }
  }, [op.settings, projector]);
  useLetterKeys();
  useShortcuts(op, {
    search: () => {
      setTab("songs");
      setTimeout(() => op.focusSearch.current(), 50);
    },
    finder: () => audio.openFinder(""),
    listen: () => void audio.finder.toggleListening(),
    type: () => ui.setLiveType(true),
    auto: () => void audio.follower.toggleFollowing(),
    verse: () => dialogs.open("verse"),
  });
  useEffect(() => guardFileDrops(), []);

  const importing = useImporting();
  const picker = useRef<HTMLInputElement>(null);
  const [editing, setEditing] = useState<{ id: string | null } | null>(null);
  const [themeEditing, setThemeEditing] = useState<{ theme: ThemeRow | null; kind?: string } | null>(null);
  const editSong = (id: string | null) => setEditing({ id });
  const [messageEditing, setMessageEditing] = useState<{ id: string } | null>(null);
  const editMessage = (id: string) => setMessageEditing({ id });
  const files = useScheduleFiles();

  return (
    <>
      <MenuBar online={op.online} onTab={(name) => setTab(name as TabName)} onProjector={() => void projector.toggle()} projectorOpen={projector.open} onScreen2={() => void projector.toggle2()} screen2Open={projector.open2} onEdit={editSong} onNewSong={() => editSong(null)} />
      <Toolbar projectorOpen={projector.open} onProjector={() => void projector.toggle()} onNew={() => editSong(null)} onImport={() => picker.current?.click()} />
      <input
        id="import-file"
        ref={picker}
        type="file"
        multiple
        hidden
        onChange={(e) => {
          void importing.addFiles([...(e.target.files ?? [])]);
          e.target.value = "";
        }}
      />
      {op.restartNeeded && (
        <div id="restart-needed" role="alert">
          Worshiply was updated. Close the black window, then run <strong>start.bat</strong> again.
        </div>
      )}
      <Workspace>
        <Schedule onNew={files.guardSchedule} onOpenEditor={editSong} onOpenMessageEditor={editMessage} />
        <Preview onEdit={editSong} onEditMessage={editMessage} />
        <Live />
      </Workspace>
      <Resources tab={tab} onTab={setTab} onEdit={editSong} onNew={() => editSong(null)} onEditTheme={(theme, kind) => setThemeEditing({ theme, kind })} onEditMessage={editMessage} />
      <MessageEditor open={messageEditing !== null} messageId={messageEditing?.id ?? null} onClose={() => setMessageEditing(null)} />
      <SettingsDialog />
      <ScreensDialog />
      <CountdownDialog />
      <OptionsDialog />
      <AlertsDialog />
      <SimpleAlertDialog />
      <BiblesDialog />
      <VerseDialog />
      <ScriptureListener />
      <RemoteDialog />
      <LogDialog />
      <HelpDialog />
      <VideoHelpDialog />
      <StreamDialog />
      <Tour />
      <SongEditor open={editing !== null} songId={editing?.id ?? null} onClose={() => setEditing(null)} />
      <ThemeEditor open={themeEditing !== null} theme={themeEditing?.theme ?? null} kind={themeEditing?.kind} onClose={() => setThemeEditing(null)} />
    </>
  );
}

export function App() {
  return (
    <ToastProvider>
      <MenuProvider>
        <OperatorProvider>
          <UiProvider>
          <ScheduleFilesProvider>
          <LayoutProvider>
            <DialogProvider>
              <UpdatesProvider>
              <AudioProvider>
                <Screen />
              </AudioProvider>
              </UpdatesProvider>
            </DialogProvider>
          </LayoutProvider>
          </ScheduleFilesProvider>
          </UiProvider>
        </OperatorProvider>
      </MenuProvider>
    </ToastProvider>
  );
}
