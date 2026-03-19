import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router';
import { X, ExternalLink } from 'lucide-react';
import { fetchIssue, type Issue } from '../api';

type Perspective = 'overall' | 'left' | 'center' | 'right';

export function IssuePage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [activePerspective, setActivePerspective] = useState<Perspective>('overall');
  const [issue, setIssue] = useState<Issue | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) {
      setLoading(false);
      setError('이슈 ID가 없습니다.');
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchIssue(id)
      .then((data) => {
        if (!cancelled) setIssue(data);
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : '이슈를 불러오지 못했습니다.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [id]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: 'rgba(0,0,0,0.7)' }}>
        <div className="text-white">불러오는 중...</div>
      </div>
    );
  }

  if (error || !issue) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: '#0e1117' }}>
        <div className="text-white text-center">
          <h2 className="text-2xl font-bold mb-4">{error || '이슈를 찾을 수 없습니다.'}</h2>
          <button
            onClick={() => navigate('/')}
            className="px-6 py-3 rounded-full"
            style={{ backgroundColor: '#6366f1' }}
          >
            메인으로 돌아가기
          </button>
        </div>
      </div>
    );
  }

  const getSummaryContent = () => {
    switch (activePerspective) {
      case 'left':
        return issue.left_summary;
      case 'center':
        return issue.center_summary;
      case 'right':
        return issue.right_summary;
      default:
        return issue.overall_summary;
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{ backgroundColor: 'rgba(0,0,0,0.7)' }}>
      <div
        className="relative w-full max-w-md rounded-3xl shadow-2xl overflow-hidden"
        style={{
          backgroundColor: '#1e2130',
          maxHeight: '90vh',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <button
          onClick={() => navigate('/')}
          className="absolute top-4 right-4 z-10 p-2 rounded-full transition-colors"
          style={{ backgroundColor: 'rgba(255,255,255,0.2)' }}
        >
          <X className="w-6 h-6 text-white" />
        </button>

        <div className="overflow-y-auto p-6 pt-16" style={{ flex: 1 }}>
          <h1 className="text-2xl font-bold text-white mb-6 flex items-start gap-2">
            <span className="text-3xl">👤</span>
            <span className="flex-1">{issue.cluster_label}</span>
          </h1>

          {activePerspective === 'overall' && issue.common_facts.length > 0 && (
            <div className="mb-6">
              <h2 className="text-lg font-semibold text-white mb-3 flex items-center gap-2">
                <span className="text-xl">✅</span>
                <span>공통 사실</span>
              </h2>
              <ul className="space-y-2">
                {issue.common_facts.map((fact, index) => (
                  <li key={index} className="text-gray-300 pl-7">
                    • {fact}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {activePerspective === 'left' && (
            <div className="mb-6">
              <h2 className="text-lg font-semibold text-white mb-3 flex items-center gap-2">
                <span className="text-xl">🔵</span>
                <span>진보 요약</span>
              </h2>
              <p className="text-gray-300 leading-relaxed pl-7">
                {issue.left_summary || '(요약 없음)'}
              </p>
            </div>
          )}

          {activePerspective === 'center' && (
            <div className="mb-6">
              <h2 className="text-lg font-semibold text-white mb-3 flex items-center gap-2">
                <span className="text-xl">⚪</span>
                <span>중도 요약</span>
              </h2>
              <p className="text-gray-300 leading-relaxed pl-7">
                {issue.center_summary || '(요약 없음)'}
              </p>
            </div>
          )}

          {activePerspective === 'right' && (
            <div className="mb-6">
              <h2 className="text-lg font-semibold text-white mb-3 flex items-center gap-2">
                <span className="text-xl">🔴</span>
                <span>보수 요약</span>
              </h2>
              <p className="text-gray-300 leading-relaxed pl-7">
                {issue.right_summary || '(요약 없음)'}
              </p>
            </div>
          )}

          {activePerspective === 'overall' && issue.overall_summary && (
            <div className="mb-6">
              <h2 className="text-lg font-semibold text-white mb-3">전체 요약</h2>
              <p className="text-gray-300 leading-relaxed">{issue.overall_summary}</p>
            </div>
          )}

          {!getSummaryContent() && activePerspective !== 'overall' && (
            <p className="text-gray-400 mb-6">(해당 관점 요약이 없습니다.)</p>
          )}

          <div className="mb-6">
            <h3 className="text-sm font-semibold text-gray-400 mb-3 flex items-center gap-2">
              <span>📊</span>
              <span>
                성향 분포: 좌 {issue.political_distribution.left}% · 중도 {issue.political_distribution.center}% · 우 {issue.political_distribution.right}%
              </span>
            </h3>
            <div className="flex w-full h-4 rounded-full overflow-hidden">
              <div
                className="transition-all duration-500"
                style={{ width: `${issue.political_distribution.left}%`, backgroundColor: '#3b82f6' }}
              />
              <div
                className="transition-all duration-500"
                style={{ width: `${issue.political_distribution.center}%`, backgroundColor: '#9ca3af' }}
              />
              <div
                className="transition-all duration-500"
                style={{ width: `${issue.political_distribution.right}%`, backgroundColor: '#ef4444' }}
              />
            </div>
          </div>

          <div className="mb-6">
            <h3 className="text-sm font-semibold text-gray-400 mb-3">관련 기사</h3>
            <div className="space-y-2">
              {issue.articles.map((article) => (
                <a
                  key={article.id}
                  href={article.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block p-3 rounded-2xl transition-all duration-200 hover:opacity-80"
                  style={{ backgroundColor: '#0e1117' }}
                >
                  <div className="flex items-start gap-2">
                    <div className="flex-1">
                      <p className="text-white text-sm mb-1">{article.title}</p>
                      <span
                        className="inline-block px-2 py-1 rounded-full text-xs font-semibold"
                        style={{
                          backgroundColor:
                            article.political_leaning === 'left'
                              ? '#3b82f620'
                              : article.political_leaning === 'center'
                                ? '#9ca3af20'
                                : '#ef444420',
                          color:
                            article.political_leaning === 'left'
                              ? '#3b82f6'
                              : article.political_leaning === 'center'
                                ? '#9ca3af'
                                : '#ef4444',
                        }}
                      >
                        {article.political_leaning === 'left' ? '진보' : article.political_leaning === 'center' ? '중도' : '보수'}
                      </span>
                    </div>
                    <ExternalLink className="w-4 h-4 text-gray-400 flex-shrink-0 mt-1" />
                  </div>
                </a>
              ))}
            </div>
          </div>
        </div>

        <div className="p-4" style={{ backgroundColor: '#1e2130', borderTop: '1px solid #374151' }}>
          <div className="grid grid-cols-3 gap-2">
            <button
              onClick={() => setActivePerspective(activePerspective === 'left' ? 'overall' : 'left')}
              className="py-3 rounded-xl font-semibold text-sm transition-all duration-200"
              style={{
                backgroundColor: activePerspective === 'left' ? '#3b82f6' : '#0e1117',
                color: activePerspective === 'left' ? '#ffffff' : '#3b82f6',
                transform: activePerspective === 'left' ? 'scale(1.05)' : 'scale(1)',
              }}
            >
              진보
            </button>
            <button
              onClick={() => setActivePerspective(activePerspective === 'center' ? 'overall' : 'center')}
              className="py-3 rounded-xl font-semibold text-sm transition-all duration-200"
              style={{
                backgroundColor: activePerspective === 'center' ? '#9ca3af' : '#0e1117',
                color: activePerspective === 'center' ? '#ffffff' : '#9ca3af',
                transform: activePerspective === 'center' ? 'scale(1.05)' : 'scale(1)',
              }}
            >
              중도
            </button>
            <button
              onClick={() => setActivePerspective(activePerspective === 'right' ? 'overall' : 'right')}
              className="py-3 rounded-xl font-semibold text-sm transition-all duration-200"
              style={{
                backgroundColor: activePerspective === 'right' ? '#ef4444' : '#0e1117',
                color: activePerspective === 'right' ? '#ffffff' : '#ef4444',
                transform: activePerspective === 'right' ? 'scale(1.05)' : 'scale(1)',
              }}
            >
              보수
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
