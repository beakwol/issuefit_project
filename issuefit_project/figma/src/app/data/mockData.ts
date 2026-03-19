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

export const mockIssues: Issue[] = [
  {
    id: '1',
    cluster_label: '기후변화 대응 정책 논쟁',
    thumbnail: 'https://images.unsplash.com/photo-1585509841077-b8668e20c5d6?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxjbGltYXRlJTIwY2hhbmdlJTIwcG9saWN5JTIwZW52aXJvbm1lbnR8ZW58MXx8fHwxNzczODE3NjQwfDA&ixlib=rb-4.1.0&q=80&w=1080',
    common_facts: [
      '정부가 2050 탄소중립 목표를 재확인했다.',
      '재생에너지 비중 확대와 산업계 지원 방안이 핵심 의제다.',
      '환경단체와 산업계 간 의견 차이가 존재한다.',
    ],
    overall_summary:
      '정부의 새로운 기후변화 대응 정책이 발표되면서 각계의 반응이 엇갈리고 있습니다. 탄소중립 목표 달성을 위한 구체적인 로드맵과 산업계 지원 방안이 핵심 쟁점으로 떠올랐습니다. 환���단체는 더욱 강력한 규제를 요구하는 반면, 산업계는 현실적인 이행 방안 마련을 촉구하고 있습니다.',
    left_summary:
      '정부의 기후변화 대응 정책이 여전히 미흡하다. 2050 탄소중립 목표 달성을 위해서는 더욱 과감한 탄소세 도입과 재생에너지 투자 확대가 필요하다. 기업의 환경 책임을 강화하고 녹색 일자리 창출에 대한 정부 지원을 늘려야 한다.',
    center_summary:
      '환경 보호와 경제 성장의 균형이 중요하다. 탄소중립 목표 달성이 중요하지만, 산업계의 경쟁력 저하를 막기 위한 단계적 접근이 필요하다. 재생에너지 전환 과정에서 일자리를 잃을 수 있는 근로자들을 위한 재교육 프로그램과 전환 지원책이 함께 마련되어야 한다.',
    right_summary:
      '급진적인 탄소중립 정책은 국가 경제에 부담을 줄 수 있다. 원자력 발전을 포함한 다양한 에너지원을 활용하는 현실적인 접근이 필요하다. 과도한 환경 규제가 기업 경쟁력을 약화시키고 일자리를 감소시킬 수 있으므로, 기술 혁신과 시장 메커니즘을 통한 점진적 변화가 바람직하다.',
    articles: [
      {
        id: 'a1',
        title: '환경단체 "2050 탄소중립, 더 강력한 규제 필요"',
        url: '#',
        political_leaning: 'left',
      },
      {
        id: 'a2',
        title: '정부, 기후변화 대응 로드맵 발표... 산업계 지원 강화',
        url: '#',
        political_leaning: 'center',
      },
      {
        id: 'a3',
        title: '경제단체 "과도한 환경규제, 기업 경쟁력 약화 우려"',
        url: '#',
        political_leaning: 'right',
      },
      {
        id: 'a4',
        title: '재생에너지 투자 확대... 녹색 일자리 창출 기대',
        url: '#',
        political_leaning: 'left',
      },
      {
        id: 'a5',
        title: '원전 활용한 탄소중립, 현실적 대안으로 부상',
        url: '#',
        political_leaning: 'right',
      },
    ],
    political_distribution: {
      left: 35,
      center: 30,
      right: 35,
    },
  },
  {
    id: '2',
    cluster_label: '부동산 정책 개편안',
    thumbnail: 'https://images.unsplash.com/photo-1718755923874-587a925767ce?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxyZWFsJTIwZXN0YXRlJTIwaG91c2luZyUyMGFwYXJ0bWVudHxlbnwxfHx8fDE3NzM4MTc2NDB8MA&ixlib=rb-4.1.0&q=80&w=1080',
    common_facts: [
      '정부가 새로운 부동산 정책 개편안을 발표했다.',
      '규제 완화와 공급 확대가 주요 내용이다.',
      '주택 가격 안정화가 정책 목표다.',
    ],
    overall_summary:
      '정부의 새로운 부동산 정책 개편안이 발표되면서 주택시장에 큰 파장이 예상됩니다. 규제 완화와 공급 확대를 골자로 한 이번 정책은 주택 가격 안정화와 실수요자 보호를 목표로 합니다. 하지만 투기 재발 우려와 실효성 논란이 동시에 제기되고 있습니다.',
    left_summary:
      '부동산 규제 완화가 투기를 부추기고 집값 상승을 초래할 것이다. 공공주택 공급 확대와 임대료 상한제 강화 등 수요자 중심의 정책이 필요하다. 다주택자에 대한 세금 강화와 실거주 의무 확대를 통해 투기 수요를 차단해야 한다.',
    center_summary:
      '시장 안정화를 위해 공급과 수요 양측 정책의 균형이 필요하다. 무분별한 규제 완화보다는 지역별 특성을 고려한 맞춤형 정책이 효과적이다. 실수요자를 위한 금융 지원을 강화하되, 투기 방지 장치도 함께 마련해야 한다.',
    right_summary:
      '과도한 규제가 주택 공급을 막고 시장을 왜곡시켰다. 규제 완화와 민간 주도의 공급 확대가 집값 안정의 핵심이다. 재건축·재개발 규제 완화와 세금 부담 경감을 통해 시장 활성화가 필요하다.',
    articles: [
      {
        id: 'b1',
        title: '부동산 규제 완화, 투기 재발 우려 커져',
        url: '#',
        political_leaning: 'left',
      },
      {
        id: 'b2',
        title: '정부 "주택 공급 확대로 시장 안정 도모"',
        url: '#',
        political_leaning: 'center',
      },
      {
        id: 'b3',
        title: '재건축 규제 완화... 건설업계 환영',
        url: '#',
        political_leaning: 'right',
      },
      {
        id: 'b4',
        title: '공공주택 공급 확대 시급... 실수요자 보호 필요',
        url: '#',
        political_leaning: 'left',
      },
    ],
    political_distribution: {
      left: 40,
      center: 25,
      right: 35,
    },
  },
  {
    id: '3',
    cluster_label: '교육 개혁안 발표',
    thumbnail: 'https://images.unsplash.com/photo-1759922378123-a1f4f1e39bae?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxlZHVjYXRpb24lMjBzdHVkZW50cyUyMGNsYXNzcm9vbSUyMGxlYXJuaW5nfGVufDF8fHx8MTc3MzgxNzY0MXww&ixlib=rb-4.1.0&q=80&w=1080',
    common_facts: [
      '새로운 교육 개혁안이 발표되었다.',
      '대입 제도 개선과 고교 학점제 확대가 주요 내용이다.',
      '교육 격차 해소가 중요 과제로 제시되었다.',
    ],
    overall_summary:
      '새로운 교육 개혁안이 발표되면서 학생, 학부모, 교육계의 관심이 집중되고 있습니다. 대입 제도 개선, 고교 학점제 확대, 교육 격차 해소 방안 등이 주요 내용입니다. 교육의 공정성과 창의성 향상을 동시에 추구하는 이번 개혁안을 두고 찬반 논쟁이 뜨겁습니다.',
    left_summary:
      '교육 기회의 평등이 최우선이다. 사교육비 경감을 위한 공교육 강화, 저소득층 학생 지원 확대, 특목고 폐지가 필요하다. 수능 위주의 평가에서 벗어나 학생의 다양한 능력을 평가하는 시스템으로의 전환이 필요하다.',
    center_summary:
      '현실적이고 단계적인 교육 개혁을 지지한다. 대입 제도의 급격한 변화보다는 점진적 개선이 혼란을 줄일 수 있다. 공교육 내실화와 함께 학생 선택권 보장도 중요하며, 다양한 교육 방식의 공존이 필요하다.',
    right_summary:
      '교육의 수월성과 경쟁력 강화가 중요하다. 자율형 사립고와 특목고의 존치, 학생 선택권 확대, 능력에 따른 차등 교육을 옹호한다. 과도한 평등 지향 정책이 우수 인재 ��성을 저해할 수 있으므로, 학업 성취도 향상에 초점을 맞춰야 한다.',
    articles: [
      {
        id: 'c1',
        title: '교육 격차 해소, 공교육 강화가 답',
        url: '#',
        political_leaning: 'left',
      },
      {
        id: 'c2',
        title: '대입 제도 개선안 발표... 학생·학부모 반응 엇갈려',
        url: '#',
        political_leaning: 'center',
      },
      {
        id: 'c3',
        title: '자사고·특목고 존치... 학생 선택권 보장해야',
        url: '#',
        political_leaning: 'right',
      },
      {
        id: 'c4',
        title: '고교 학점제 전면 시행... 교육 현장 혼란 우려',
        url: '#',
        political_leaning: 'center',
      },
    ],
    political_distribution: {
      left: 38,
      center: 32,
      right: 30,
    },
  },
];