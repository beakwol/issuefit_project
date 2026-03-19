import { useState } from 'react';
import { useNavigate } from 'react-router';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { mockIssues } from '../data/mockData';

export function MainPage() {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [touchStart, setTouchStart] = useState(0);
  const [touchEnd, setTouchEnd] = useState(0);
  const navigate = useNavigate();

  const handleCardClick = (id: string) => {
    navigate(`/issue/${id}`);
  };

  const handlePrevious = () => {
    setCurrentIndex((prev) => (prev > 0 ? prev - 1 : mockIssues.length - 1));
  };

  const handleNext = () => {
    setCurrentIndex((prev) => (prev < mockIssues.length - 1 ? prev + 1 : 0));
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

    if (distance > minSwipeDistance) {
      // Swiped left - next
      handleNext();
    } else if (distance < -minSwipeDistance) {
      // Swiped right - previous
      handlePrevious();
    }

    setTouchStart(0);
    setTouchEnd(0);
  };

  return (
    <div className="min-h-screen" style={{ backgroundColor: '#f5f5f5' }}>
      {/* Header */}
      <div className="sticky top-0 z-10 p-4 flex items-center gap-2" style={{ backgroundColor: '#ffffff' }}>
        <div className="text-2xl">📰</div>
        <h1 className="text-2xl font-bold" style={{ color: '#1e2130' }}>
          IssueFit
        </h1>
      </div>

      {/* Card Carousel Container */}
      <div className="flex items-center justify-center p-6 pt-12 relative" style={{ minHeight: 'calc(100vh - 80px)' }}>
        {/* Left Arrow */}
        <button
          className="absolute left-4 top-1/2 transform -translate-y-1/2 z-20 bg-white rounded-full p-3 shadow-lg hover:bg-gray-100 transition-colors"
          onClick={handlePrevious}
          aria-label="이전 이슈로 이동"
        >
          <ChevronLeft size={28} color="#1e2130" />
        </button>

        <div className="relative w-full max-w-md" style={{ height: '520px' }}>
          {/* Background Cards */}
          {mockIssues.map((issue, index) => {
            const offset = index - currentIndex;
            const isVisible = Math.abs(offset) <= 1;

            if (!isVisible) return null;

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
                  {/* Thumbnail Image */}
                  <div className="relative w-full h-full">
                    <img
                      src={issue.thumbnail}
                      alt={issue.cluster_label}
                      className="w-full h-full object-cover"
                    />
                    {/* Dark Gradient Overlay */}
                    <div
                      className="absolute inset-0"
                      style={{
                        background:
                          'linear-gradient(to bottom, rgba(0,0,0,0.2) 0%, rgba(0,0,0,0.7) 100%)',
                      }}
                    />
                    {/* Title Overlay */}
                    <div className="absolute bottom-0 left-0 right-0 p-8">
                      <h2 className="text-3xl font-bold text-white leading-tight">{issue.cluster_label}</h2>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Right Arrow */}
        <button
          className="absolute right-4 top-1/2 transform -translate-y-1/2 z-20 bg-white rounded-full p-3 shadow-lg hover:bg-gray-100 transition-colors"
          onClick={handleNext}
          aria-label="다음 이슈로 이동"
        >
          <ChevronRight size={28} color="#1e2130" />
        </button>
      </div>

      {/* Page Indicators */}
      <div className="flex justify-center gap-2 pb-8">
        {mockIssues.map((_, index) => (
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