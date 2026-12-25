export type Role = "admin" | "member";

export type UserRef = {
  id: string;
  username: string;
};

export type SessionUser = UserRef & {
  role: Role;
};

export type DirectoryUser = UserRef & {
  role?: Role;
  group_ids?: string[];
};

export type NoteSummary = {
  id: string;
  title: string;
  owner: UserRef;
  company_wide: boolean;
  shared_directly: boolean;
  updated_at: string;
  updated_by: UserRef;
  version: number;
};

export type ShareSet = {
  company_wide: boolean;
  users: UserRef[];
};

export type NoteDetail = NoteSummary & {
  body: string;
  created_at: string;
  shares: ShareSet;
};

export type GroupSummary = {
  id: string;
  name: string;
  member_count: number;
  created_at: string;
};

export type GroupDetail = {
  id: string;
  name: string;
  created_at: string;
  members: UserRef[];
};

export type ApiErrorBody = {
  error: {
    code: string;
    message: string;
  };
  current?: NoteDetail;
};
