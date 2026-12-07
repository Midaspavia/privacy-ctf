/**
 * The contract between the frontend and the backend.
 * Every interface here is the JSON body of one endpoint (see API.md).
 */

export type Status = 'locked' | 'open' | 'solved';
export type Difficulty = 'Easy' | 'Medium' | 'Hard';

/** POST /api/session */
export interface SessionInfo {
  code: string;
  created: boolean;
}

/** GET /api/storylines */
export interface Storyline {
  id: string;
  title: string;
  /** from the easiest to the hardest of its challenges, e.g. "Easy → Hard", or "Hard" if all are */
  difficulty: string;
  blurb: string;
  challenges: ChallengeSummary[];
}

export interface ChallengeSummary {
  id: string;
  title: string;
  difficulty: Difficulty;
  status: Status;
}

export interface Column {
  name: string;
  type: string;
  /** e.g. a constraint such as "PRIMARY KEY (must be unique)" */
  note?: string;
}

export interface TableInfo {
  name: string;
  columns: Column[];
}

export interface Fact {
  label: string;
  value: string;
  /** true if the value comes from the notebook (a note of an earlier challenge) */
  notebook: boolean;
}

/** A piece of a note. highlight = a value worth remembering, shown highlighted. */
export interface NotePart {
  text: string;
  highlight: boolean;
}

/** The note of one solved challenge. GET /api/notebook returns a list of these. */
export interface NotebookEntry {
  challengeId: string;
  title: string;
  /** the whole note as plain text */
  note: string;
  /** the same note in parts, to show the highlighted values */
  noteParts: NotePart[];
}

export interface Finale {
  headline: string;
  summary: string;
  lesson: string;
}

/** Shown after a challenge is solved. */
export interface Solution {
  note: string;
  noteParts: NotePart[];
  why: string;
  preventTitle: string;
  preventText: string;
  nextChallengeId: string | null;
  /** only set on the last challenge of a storyline */
  finale: Finale | null;
}

/** GET /api/challenges/{id} */
export interface Challenge {
  id: string;
  storylineId: string;
  storylineTitle: string;
  title: string;
  difficulty: Difficulty;
  status: Status;
  story: string;
  facts: Fact[];
  task: string;
  answerLabel: string;
  placeholder: string;
  starterSql: string;
  tables: TableInfo[];
  /** what the SQL sandbox allows in this challenge */
  rules: string[];
  wrongAnswers: number;
  /** only the hints that are unlocked so far */
  hints: string[];
  /** set when the challenge is solved */
  solution: Solution | null;
  /** true if the challenge has a webshop (GET /api/challenges/{id}/shop) */
  hasShop: boolean;
  /** the notes of the solved earlier challenges of this storyline, in order */
  notebook: NotebookEntry[];
}

export type SqlValue = string | number | null;

/** The rows of one statement in QueryResponse.results */
export interface StatementResult {
  sql: string;
  columns: string[];
  rows: SqlValue[][];
  rowCount: number;
  truncated: boolean;
}

/** POST /api/challenges/{id}/query. columns to truncated: the last statement with rows. */
export interface QueryResponse {
  columns: string[];
  rows: SqlValue[][];
  rowCount: number;
  truncated: boolean;
  message: string | null;
  /** one entry per statement that returned rows, in order */
  results: StatementResult[];
}

/** POST /api/challenges/{id}/answer */
export interface AnswerResponse {
  correct: boolean;
  wrongAnswers: number;
  hints: string[];
  solution: Solution | null;
}

/** Body of every error response (HTTP 4xx). */
export interface ApiError {
  error: string;
}

/* -- webshop (API.md: GET/POST /api/challenges/{id}/shop...). Money is in Rappen: 1250 = CHF 12.50 -- */

export interface ShopProduct {
  productId: string;
  product: string;
  category: string;
  price: number;
}

/** one bought item, like a line on a receipt */
export interface ShopPurchase {
  saleId: number;
  productId: string;
  product: string;
  price: number;
  /** ISO 8601, UTC */
  boughtAt: string;
}

/** GET /api/challenges/{id}/shop, and the answer to a purchase or a top-up */
export interface Shop {
  name: string;
  card: string;
  week: string;
  balance: number;
  topup: number;
  products: ShopProduct[];
  /** oldest first */
  purchases: ShopPurchase[];
}

/** GET /api/challenges/{id}/shop/captcha */
export interface Captcha {
  captchaId: string;
  /** a complete SVG image made only of strokes */
  svg: string;
}

/* -- SQL help next to the editor (API.md: GET /api/sql-help) -- */

export interface SqlExample {
  title: string;
  sql: string;
  explanation: string;
}

/** a group of examples with the same goal, like "Combine tables" */
export interface SqlTopic {
  title: string;
  examples: SqlExample[];
}

export interface SqlMistake {
  problem: string;
  wrong: string;
  right: string;
}

/** GET /api/sql-help, the same for every player */
export interface SqlHelp {
  intro: string;
  topics: SqlTopic[];
  mistakes: SqlMistake[];
  moreLabel: string;
  moreUrl: string;
}
