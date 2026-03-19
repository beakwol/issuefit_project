/**
 * IssueFit 파이프라인 API 클라이언트
 * api_server.py (FastAPI) 연동
 */

/** 개발 시 Vite 프록시 사용(빈 문자열), 아니면 백엔드 절대 URL */
const API_BASE = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? '' : 'http://localhost:8000');

export interface Article {
  id: string;
  title: string;
  url: string;
  political_leaning: 'left' | 'center' | 'right';
}

export interface Issue {
  id: string;
  cluster_label: string;
  thumbnail: string;
  common_facts: string[];
  overall_summary: string;
  left_summary: string;
  center_summary: string;
  right_summary: string;
  articles: Article[];
  political_distribution: {
    left: number;
    center: number;
    right: number;
  };
}

export interface IssuesResponse {
  issues: Issue[];
}

export async function fetchIssues(): Promise<Issue[]> {
  const res = await fetch(`${API_BASE}/api/issues`);
  if (!res.ok) {
    throw new Error(`이슈 목록을 불러올 수 없습니다: ${res.status}`);
  }
  const data: IssuesResponse = await res.json();
  return data.issues;
}

export async function fetchIssue(id: string): Promise<Issue> {
  const res = await fetch(`${API_BASE}/api/issues/${encodeURIComponent(id)}`);
  if (!res.ok) {
    if (res.status === 404) throw new Error('이슈를 찾을 수 없습니다.');
    throw new Error(`이슈를 불러올 수 없습니다: ${res.status}`);
  }
  return res.json();
}
