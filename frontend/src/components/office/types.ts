export type Person = { id: number; name: string; username: string };
export type Level = "view" | "comment" | "edit" | "owner";
export type Kind = "file" | "note" | "word" | "sheet" | "slides";

export type FolderCard = {
  id: number;
  name: string;
  parent_id: number | null;
  color: string;
  mine: boolean;
  owner: Person;
};

export type DocCard = {
  id: number;
  name: string;
  kind: Kind;
  folder_id: number | null;
  owner: Person;
  mine: boolean;
  tags: string[];
  color: string;
  size: number;
  mime: string;
  filename: string;
  edited_at: string | null;
  edited_by: Person | null;
  trashed_at: string | null;
  excerpt: string;
  starred: boolean;
  shared: boolean;
  /** Personal place on the board of the notes, and reminder. */
  pinned: boolean;
  away: boolean;
  remind_at: string | null;
  /** What the add-ons know of the document, by name. */
  extras: { archive?: { at: string; format: string; href: string } };
  repeat: string;
};

export type Home = {
  view: string;
  total: number;
  /** Actions brought by add-ons and open to this person (« archive »). */
  extras: string[];
  documents: DocCard[];
  folders: FolderCard[];
  folder: FolderCard | null;
  trail: FolderCard[];
  can_add: boolean;
  can_transfer: boolean;
  can_link: boolean;
  used: number;
  quota: number;
  max_file: number;
  trash_days: number;
  kinds: { code: Kind; label: string; label_en: string; imports: string[] }[];
  templates: { id: number; name: string; kind: Kind; description: string }[];
};

export type DocInfo = DocCard & {
  description: string;
  entity_id: number;
  source: string;
  origin: { label?: string; href?: string } | null;
  can_publish: boolean;
  trail: FolderCard[];
  level: Level;
  can_share: boolean;
  links_enabled: boolean;
  link_max_days: number;
  editor: boolean;
  original: boolean;
  openable: boolean;
  exports: string[];
  /** Same as `extras` of the home screen. */
  offers: string[];
  content: unknown;
  text: string;
  epoch: number;
  seeded: boolean;
};

export type Comment = {
  id: number;
  parent_id: number | null;
  author: Person;
  body: string;
  quote: string;
  anchor: unknown;
  is_suggestion: boolean;
  replacement: string;
  status: "open" | "resolved" | "accepted" | "refused";
  closed_by: Person | null;
  at: string;
  mine: boolean;
};

export type VersionCard = {
  id: number;
  number: number;
  reason: "auto" | "named" | "import" | "restore";
  label: string;
  at: string;
  by: Person | null;
};

export type Selection = { text: string; anchor: unknown } | null;

/** What an open editor offers to the panels around it (comments, assistant). */
export type EditorHandle = {
  selection(): Selection;
  /** Text given to the assistant when nothing is selected. */
  text(): string;
  /** Show the place of a comment; false when the passage no longer exists. */
  goTo(c: Comment): boolean;
  /** Apply a suggestion; false when the passage no longer exists. */
  apply(c: Comment): boolean;
  /** Insert an accepted text of the assistant. `at` is the selection it was asked for. */
  insert(text: string, mode: "replace" | "after" | "end", at: Selection): boolean;
};
