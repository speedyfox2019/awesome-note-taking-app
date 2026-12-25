import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ApiError,
  createGroup,
  createUser,
  deleteMembership,
  listGroups,
  listUsers,
  putMembership,
  readCurrentSession,
  readGroup,
} from "../api";
import { clearSession, getStoredUser, getToken, storeUser } from "../session";
import type { DirectoryUser, GroupDetail, GroupSummary, SessionUser } from "../types";

export default function AdminPage() {
  const navigate = useNavigate();
  const [user, setUser] = useState<SessionUser | null>(getStoredUser());
  const [users, setUsers] = useState<DirectoryUser[]>([]);
  const [groups, setGroups] = useState<GroupSummary[]>([]);
  const [selectedGroup, setSelectedGroup] = useState<GroupDetail | null>(null);
  const [groupName, setGroupName] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("member");
  const [assignUserId, setAssignUserId] = useState("");
  const [assignGroupId, setAssignGroupId] = useState("");
  const [error, setError] = useState("");
  const [forbidden, setForbidden] = useState(false);

  async function refresh() {
    const [userItems, groupItems] = await Promise.all([listUsers(), listGroups()]);
    setUsers(userItems);
    setGroups(groupItems);
    if (selectedGroup) {
      setSelectedGroup(await readGroup(selectedGroup.id));
    }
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
        if (session.user.role !== "admin") {
          setForbidden(true);
          return;
        }
        await refresh();
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          clearSession();
          navigate("/login", { replace: true });
          return;
        }
        setError(err instanceof ApiError ? err.message : "Could not load the admin page.");
      });
  }, [navigate]);

  async function onCreateGroup(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await createGroup(groupName);
      setGroupName("");
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the group.");
    }
  }

  async function onCreateUser(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await createUser(username, password, role);
      setUsername("");
      setPassword("");
      setRole("member");
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the user.");
    }
  }

  async function onAssign(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await putMembership(assignGroupId, assignUserId);
      setSelectedGroup(await readGroup(assignGroupId));
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not assign the user.");
    }
  }

  async function onOpenGroup(groupId: string) {
    setError("");
    try {
      setSelectedGroup(await readGroup(groupId));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load the group.");
    }
  }

  async function onRemoveMember(userId: string) {
    if (!selectedGroup) {
      return;
    }
    setError("");
    try {
      await deleteMembership(selectedGroup.id, userId);
      setSelectedGroup(await readGroup(selectedGroup.id));
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not remove the membership.");
    }
  }

  if (forbidden) {
    return (
      <main className="page">
        <section className="card stack">
          <h1>Admin</h1>
          <p>This page is only available to administrators.</p>
          <Link to="/">Back to notes</Link>
        </section>
      </main>
    );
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
          <h1>Admin</h1>
          <p className="muted">Signed in as {user.username}</p>
        </div>
        <Link to="/">Back to notes</Link>
      </header>
      {error ? <div className="error">{error}</div> : null}

      <section className="card stack">
        <h2>Create group</h2>
        <form className="row" onSubmit={onCreateGroup}>
          <input value={groupName} onChange={(event) => setGroupName(event.target.value)} placeholder="Group name" />
          <button type="submit">Create group</button>
        </form>
      </section>

      <section className="card stack">
        <h2>Create user</h2>
        <form className="stack" onSubmit={onCreateUser}>
          <input value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Username" />
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Password"
          />
          <select value={role} onChange={(event) => setRole(event.target.value)}>
            <option value="member">member</option>
            <option value="admin">admin</option>
          </select>
          <button type="submit">Create user</button>
        </form>
      </section>

      <section className="card stack">
        <h2>Assign user to group</h2>
        <form className="stack" onSubmit={onAssign}>
          <select value={assignUserId} onChange={(event) => setAssignUserId(event.target.value)}>
            <option value="">Select user</option>
            {users.map((item) => (
              <option key={item.id} value={item.id}>
                {item.username}
              </option>
            ))}
          </select>
          <select value={assignGroupId} onChange={(event) => setAssignGroupId(event.target.value)}>
            <option value="">Select group</option>
            {groups.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
          <button type="submit">Assign</button>
        </form>
      </section>

      <section className="card stack">
        <h2>Users</h2>
        <ul>
          {users.map((item) => (
            <li key={item.id}>
              {item.username} · {item.role} · groups {(item.group_ids || []).length}
            </li>
          ))}
        </ul>
      </section>

      <section className="card stack">
        <h2>Groups</h2>
        <ul>
          {groups.map((item) => (
            <li key={item.id}>
              <button className="secondary" type="button" onClick={() => onOpenGroup(item.id)}>
                {item.name} · {item.member_count} members
              </button>
            </li>
          ))}
        </ul>
        {selectedGroup ? (
          <div>
            <h3>{selectedGroup.name} members</h3>
            <ul>
              {selectedGroup.members.map((member) => (
                <li key={member.id} className="row">
                  {member.username}
                  <button className="secondary" type="button" onClick={() => onRemoveMember(member.id)}>
                    Remove
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </section>
    </main>
  );
}
