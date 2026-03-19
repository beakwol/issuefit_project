import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { fetchIssues, type Issue } from '../api';

const PLACEHOLDER_IMAGE = 'https://images.unsplash.com/photo-1504711434969-e33886168f5c?w=800&q=80';

export function MainPage() {
  const [issues, setIssues] = useState<Issue[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [touchStart, setTouchStart] = useState(0);
  const [touchEnd, setTouchEnd] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchIssues()
      .then((data) => {
        if (!cancelled) {
          setIssues(data);
          setCurrentIndex(0);
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : '목록을 불러오지 못했습니다.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, []);

  const handleCardClick = (id: string) => {
    navigate(`/issue/${id}`);
  };

  const handlePrevious = () => {
    setCurrentIndex((prev) => (prev > 0 ? prev - 1 : issues.length - 1));
  };

  const handleNext = () => {
    setCurrentIndex((prev) => (prev < issues.length - 1 ? prev + 1 : 0));
  };

  const handleTouchStart = (e: React.TouchEvent) => {
    setTouchStart(e.targetTouches[0].clientX);
  };

  const handleTouchMove = (e: React.TouchEvent) => {
    setTouchEnd(e.targetTouches[0].clientX);
  };

  const handleTouchEnd = () => {
    if (!touchStart || !touchEnd) return;
    const distance = touchStart - touchEnd;
    const minSwipeDistance = 50;
    if (distance > minSwipeDistance) handleNext();
    else if (distance < -minSwipeDistance) handlePrevious();
    setTouchStart(0);
    setTouchEnd(0);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: '#f5f5f5' }}>
        <div className="text-center text-gray-600">
          <p className="text-lg">이슈를 불러오는 중...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6" style={{ backgroundColor: '#f5f5f5' }}>
        <div className="text-center max-w-md">
          <p className="text-red-600 mb-2">{error}</p>
          <p className="text-sm text-gray-600 mb-4">
            파이프라인을 실행한 뒤 API 서버를 띄워 주세요: <code className="bg-gray-200 px-1 rounded">python api_server.py</code>
          </p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="px-4 py-2 rounded-lg bg-gray-800 text-white"
          >
            다시 시도
          </button>
        </div>
      </div>
    );
  }

  if (issues.length === 0) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6" style={{ backgroundColor: '#f5f5f5' }}>
        <div className="text-center max-w-md text-gray-600">
          <p className="text-lg mb-2">표시할 이슈가 없습니다.</p>
          <p className="text-sm">파이프라인(크롤링 → 클러스터링 → 분류 → 요약)을 실행한 뒤 다시 시도해 주세요.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen" style={{ backgroundColor: '#f5f5f5' }}>
      <div className="sticky top-0 z-10 p-4 flex items-center gap-2" style={{ backgroundColor: '#ffffff' }}>
        <div className="text-2xl">📰</div>
        <h1 className="text-2xl font-bold" style={{ color: '#1e2130' }}>
          IssueFit
        </h1>
      </div>

      <div className="flex items-center justify-center p-6 pt-12 relative" style={{ minHeight: 'calc(100vh - 80px)' }}>
        <button
          className="absolute left-4 top-1/2 transform -translate-y-1/2 z-20 bg-white rounded-full p-3 shadow-lg hover:bg-gray-100 transition-colors"
          onClick={handlePrevious}
          aria-label="이전 이슈로 이동"
        >
          <ChevronLeft size={28} color="#1e2130" />
        </button>

        <div className="relative w-full max-w-md" style={{ height: '520px' }}>
          {issues.map((issue, index) => {
            const offset = index - currentIndex;
            const isVisible = Math.abs(offset) <= 1;
            if (!isVisible) return null;

            const thumb = issue.thumbnail || PLACEHOLDER_IMAGE;
            return (
              <div
                key={issue.id}
                className="absolute inset-0 transition-all duration-300 cursor-pointer"
                style={{
                  transform: `translateX(${offset * 20}px) scale(${1 - Math.abs(offset) * 0.1})`,
                  opacity: 1 - Math.abs(offset) * 0.3,
                  zIndex: 10 - Math.abs(offset),
                  pointerEvents: offset === 0 ? 'auto' : 'none',
                }}
                onClick={() => offset === 0 && handleCardClick(issue.id)}
                onTouchStart={handleTouchStart}
                onTouchMove={handleTouchMove}
                onTouchEnd={handleTouchEnd}
              >
                <div
                  className="w-full h-full rounded-3xl overflow-hidden shadow-2xl"
                  style={{ backgroundColor: '#1e2130' }}
                >
                  <div className="relative w-full h-full">
                    <img
                      src={thumb}
                      alt={issue.cluster_label}
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        (e.target as HTMLImageElement).src = PLACEHOLDER_IMAGE;
                      }}
                    />
                    <div
                      className="absolute inset-0"
                      style={{
                        background: 'linear-gradient(to bottom, rgba(0,0,0,0.2) 0%, rgba(0,0,0,0.7) 100%)',
                      }}
                    />
                    <div className="absolute bottom-0 left-0 right-0 p-8">
                      <h2 className="text-3xl font-bold text-white leading-tight">{issue.cluster_label}</h2>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        <button
          className="absolute right-4 top-1/2 transform -translate-y-1/2 z-20 bg-white rounded-full p-3 shadow-lg hover:bg-gray-100 transition-colors"
          onClick={handleNext}
          aria-label="다음 이슈로 이동"
        >
          <ChevronRight size={28} color="#1e2130" />
        </button>
      </div>

      <div className="flex justify-center gap-2 pb-8">
        {issues.map((_, index) => (
          <button
            key={index}
            onClick={() => setCurrentIndex(index)}
            className="transition-all duration-300 rounded-full"
            style={{
              width: index === currentIndex ? '24px' : '8px',
              height: '8px',
              backgroundColor: index === currentIndex ? '#1e2130' : '#d1d5db',
            }}
            aria-label={`이슈 ${index + 1}로 이동`}
          />
        ))}
      </div>
    </div>
  );
}
