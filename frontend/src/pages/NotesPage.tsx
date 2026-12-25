import { FormEvent, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ApiError,
  createNote,
  deleteCurrentSession,
  deleteShare,
  listNotes,
  listUsers,
  readCurrentSession,
  readNote,
  replaceNote,
  replaceShares,
  versionFromEtag,
} from "../api";
import { clearSession, getStoredUser, getToken, storeUser } from "../session";
import type { DirectoryUser, NoteDetail, NoteSummary, SessionUser } from "../types";

function shareLabel(note: NoteSummary): string {
  if (note.shared_directly && note.company_wide) {
    return "direct and company-wide";
  }
  if (note.shared_directly) {
    return "direct share";
  }
  if (note.company_wide) {
    return "company-wide";
  }
  return "private";
}

export default function NotesPage() {
  const navigate = useNavigate();
  const [user, setUser] = useState<SessionUser | null>(getStoredUser());
  const [owned, setOwned] = useState<NoteSummary[]>([]);
  const [shared, setShared] = useState<NoteSummary[]>([]);
  const [directory, setDirectory] = useState<DirectoryUser[]>([]);
  const [selected, setSelected] = useState<NoteDetail | null>(null);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [version, setVersion] = useState(1);
  const [dirty, setDirty] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newBody, setNewBody] = useState("");
  const [shareIds, setShareIds] = useState<string[]>([]);
  const [companyWide, setCompanyWide] = useState(false);
  const [conflict, setConflict] = useState<NoteDetail | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const isOwner = Boolean(user && selected && selected.owner.id === user.id);
  const saveBlocked = Boolean(conflict);

  const shareChoices = useMemo(
    () => directory.filter((item) => item.id !== user?.id),
    [directory, user],
  );

  function handleAuthFailure(err: unknown) {
    if (err instanceof ApiError && err.status === 401) {
      clearSession();
      navigate("/login", { replace: true });
      return true;
    }
    return false;
  }

  async function loadLists() {
    const [ownedItems, sharedItems, users] = await Promise.all([
      listNotes("owned"),
      listNotes("shared"),
      listUsers(),
    ]);
    setOwned(ownedItems);
    setShared(sharedItems);
    setDirectory(users);
  }

  async function openNote(noteId: string) {
    const result = await readNote(noteId);
    setSelected(result.note);
    setTitle(result.note.title);
    setBody(result.note.body);
    setVersion(versionFromEtag(result.etag, result.note.version));
    setDirty(false);
    setConflict(null);
    setShareIds(result.note.shares.users.map((item) => item.id));
    setCompanyWide(result.note.shares.company_wide);
  }

  useEffect(() => {
    const token = getToken();
    if (!token) {
      navigate("/login", { replace: true });
      return;
    }
    readCurrentSession()
      .then(async (session) => {
        storeUser(session.user);
        setUser(session.user);
        await loadLists();
      })
      .catch((err) => {
        if (!handleAuthFailure(err)) {
          setError(err instanceof ApiError ? err.message : "Could not restore the session.");
        }
      });
  }, [navigate]);

  async function onLogout() {
    try {
      await deleteCurrentSession();
    } catch {
      // Local logout still proceeds if the server session is already gone.
    }
    clearSession();
    navigate("/login", { replace: true });
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await createNote(newTitle, newBody);
      setNewTitle("");
      setNewBody("");
      await loadLists();
      await openNote(created.note.id);
    } catch (err) {
      if (!handleAuthFailure(err)) {
        setError(err instanceof ApiError ? err.message : "Could not create the note.");
      }
    } finally {
      setBusy(false);
    }
  }

  async function saveWithVersion(nextVersion: number) {
    if (!selected) {
      return;
    }
    setBusy(true);
    setError("");
    try {
      const saved = await replaceNote(selected.id, title, body, nextVersion);
      setSelected(saved.note);
      setTitle(saved.note.title);
      setBody(saved.note.body);
      setVersion(versionFromEtag(saved.etag, saved.note.version));
      setDirty(false);
      setConflict(null);
      await loadLists();
    } catch (err) {
      if (handleAuthFailure(err)) {
        return;
      }
      if (err instanceof ApiError && err.status === 412 && err.current) {
        setConflict(err.current);
        return;
      }
      if (err instanceof ApiError && err.status === 428) {
        setError("Save was missing the note version. Reloading the current note.");
        await openNote(selected.id);
        return;
      }
      if (err instanceof ApiError && err.status === 404) {
        setError("This note is no longer available.");
        setSelected(null);
        await loadLists();
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not save the note.");
    } finally {
      setBusy(false);
    }
  }

  async function onRefreshNote() {
    if (!selected) {
      return;
    }
    setError("");
    try {
      const result = await readNote(selected.id);
      const nextVersion = versionFromEtag(result.etag, result.note.version);
      if (dirty && nextVersion !== version) {
        setConflict(result.note);
        return;
      }
      setSelected(result.note);
      setTitle(result.note.title);
      setBody(result.note.body);
      setVersion(nextVersion);
      setDirty(false);
      setShareIds(result.note.shares.users.map((item) => item.id));
      setCompanyWide(result.note.shares.company_wide);
    } catch (err) {
      if (!handleAuthFailure(err)) {
        setError(err instanceof ApiError ? err.message : "Could not refresh the note.");
      }
    }
  }

  async function onSaveShares(event: FormEvent) {
    event.preventDefault();
    if (!selected) {
      return;
    }
    setBusy(true);
    setError("");
    try {
      await replaceShares(selected.id, shareIds, companyWide);
      await openNote(selected.id);
      await loadLists();
    } catch (err) {
      if (!handleAuthFailure(err)) {
        setError(err instanceof ApiError ? err.message : "Could not save sharing.");
      }
    } finally {
      setBusy(false);
    }
  }

  async function onRemoveShare(userId: string) {
    if (!selected) {
      return;
    }
    setError("");
    try {
      await deleteShare(selected.id, userId);
      await openNote(selected.id);
    } catch (err) {
      if (!handleAuthFailure(err)) {
        setError(err instanceof ApiError ? err.message : "Could not remove the share.");
      }
    }
  }

  function loadServerVersion() {
    if (!conflict) {
      return;
    }
    if (!window.confirm("Discard your unsaved text and load the server version?")) {
      return;
    }
    setSelected(conflict);
    setTitle(conflict.title);
    setBody(conflict.body);
    setVersion(conflict.version);
    setDirty(false);
    setConflict(null);
    setShareIds(conflict.shares.users.map((item) => item.id));
    setCompanyWide(conflict.shares.company_wide);
  }

  if (!user) {
    return (
      <main className="page">
        <p>Loading session...</p>
      </main>
    );
  }

  return (
    <main className="page stack">
      <header className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <h1>Notes</h1>
          <p className="muted">Signed in as {user.username}</p>
        </div>
        <div className="row">
          {user.role === "admin" ? <Link to="/admin">Admin</Link> : null}
          <button className="secondary" type="button" onClick={() => loadLists().catch((err) => setError(String(err)))}>
            Refresh lists
          </button>
          <button type="button" onClick={onLogout}>
            Log out
          </button>
        </div>
      </header>

      {error ? <div className="error">{error}</div> : null}

      <section className="card">
        <h2>Create note</h2>
        <form className="stack" onSubmit={onCreate}>
          <label>
            Title
            <input value={newTitle} onChange={(event) => setNewTitle(event.target.value)} />
          </label>
          <label>
            Body
            <textarea value={newBody} onChange={(event) => setNewBody(event.target.value)} />
          </label>
          <button type="submit" disabled={busy}>
            Create
          </button>
        </form>
      </section>

      <div className="layout">
        <aside className="card stack">
          <h2>Own notes</h2>
          <ul className="note-list">
            {owned.map((note) => (
              <li key={note.id}>
                <button
                  type="button"
                  className={selected?.id === note.id ? "active" : ""}
                  onClick={() => openNote(note.id).catch((err) => setError(err instanceof ApiError ? err.message : "Could not open note."))}
                >
                  {note.title || "(untitled)"}
                  {note.company_wide ? " · company-wide" : ""}
                </button>
              </li>
            ))}
          </ul>
          <h2>Shared with me</h2>
          <ul className="note-list">
            {shared.map((note) => (
              <li key={note.id}>
                <button
                  type="button"
                  className={selected?.id === note.id ? "active" : ""}
                  onClick={() => openNote(note.id).catch((err) => setError(err instanceof ApiError ? err.message : "Could not open note."))}
                >
                  {note.title || "(untitled)"}
                  <div className="muted">
                    {note.owner.username} · {shareLabel(note)}
                  </div>
                </button>
              </li>
            ))}
          </ul>
        </aside>

        <section className="card stack">
          {selected ? (
            <>
              <div className="row" style={{ justifyContent: "space-between" }}>
                <div>
                  <h2>Editor</h2>
                  <p className="muted">
                    Owner {selected.owner.username} · version {version} · updated {selected.updated_at} by{" "}
                    {selected.updated_by.username}
                  </p>
                </div>
                <button className="secondary" type="button" onClick={onRefreshNote}>
                  Refresh
                </button>
              </div>

              {conflict ? (
                <div className="conflict">
                  <h3>This note changed since it was opened</h3>
                  <p>
                    {conflict.updated_by.username === user.username
                      ? "The note was saved again, possibly in another tab."
                      : `${conflict.updated_by.username} saved a newer version.`}{" "}
                    Updated {conflict.updated_at}.
                  </p>
                  <div className="conflict-grid">
                    <div>
                      <strong>Your unsaved text</strong>
                      <pre>
                        {title}
                        {"\n\n"}
                        {body}
                      </pre>
                    </div>
                    <div>
                      <strong>Server version</strong>
                      <pre>
                        {conflict.title}
                        {"\n\n"}
                        {conflict.body}
                      </pre>
                    </div>
                  </div>
                  <div className="row">
                    <button className="secondary" type="button" onClick={() => undefined}>
                      Keep editing locally
                    </button>
                    <button className="secondary" type="button" onClick={loadServerVersion}>
                      Load server version
                    </button>
                    <button type="button" onClick={() => saveWithVersion(conflict.version)}>
                      Save mine on top of the server version
                    </button>
                  </div>
                </div>
              ) : null}

              <label>
                Title
                <input
                  value={title}
                  onChange={(event) => {
                    setTitle(event.target.value);
                    setDirty(true);
                  }}
                />
              </label>
              <label>
                Body
                <textarea
                  value={body}
                  onChange={(event) => {
                    setBody(event.target.value);
                    setDirty(true);
                  }}
                />
              </label>
              <button type="button" disabled={busy || saveBlocked} onClick={() => saveWithVersion(version)}>
                Save
              </button>

              <h3>Sharing</h3>
              {isOwner ? (
                <form className="stack" onSubmit={onSaveShares}>
                  <label className="row">
                    <input
                      type="checkbox"
                      checked={companyWide}
                      onChange={(event) => setCompanyWide(event.target.checked)}
                      style={{ width: "auto" }}
                    />
                    Share with the entire company
                  </label>
                  <div className="stack">
                    {shareChoices.map((item) => (
                      <label className="row" key={item.id}>
                        <input
                          type="checkbox"
                          checked={shareIds.includes(item.id)}
                          onChange={(event) => {
                            setShareIds((current) =>
                              event.target.checked
                                ? [...current, item.id]
                                : current.filter((id) => id !== item.id),
                            );
                          }}
                          style={{ width: "auto" }}
                        />
                        {item.username}
                        {selected.shares.users.some((share) => share.id === item.id) ? (
                          <button
                            className="secondary"
                            type="button"
                            onClick={() => onRemoveShare(item.id)}
                          >
                            Remove
                          </button>
                        ) : null}
                      </label>
                    ))}
                  </div>
                  <button type="submit" disabled={busy}>
                    Save sharing
                  </button>
                </form>
              ) : (
                <p className="muted">
                  {selected.shares.company_wide ? "Company-wide. " : ""}
                  Shared with:{" "}
                  {selected.shares.users.map((item) => item.username).join(", ") || "nobody"}
                </p>
              )}
            </>
          ) : (
            <p className="muted">Select a note to read and edit it.</p>
          )}
        </section>
      </div>
    </main>
  );
}
