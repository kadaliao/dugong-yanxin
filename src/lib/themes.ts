/** 12 个主题的编码色取自国际年代地层表的标准配色 */
export const THEMES = [
  { slug: 'industry', name: '工业与产业升级', short: '工业', color: '#67A599', strata: '石炭系' },
  { slug: 'population', name: '人口与社会化抚养', short: '人口', color: '#F0047F', strata: '太古宇' },
  { slug: 'land', name: '城市、乡村与土地', short: '城乡', color: '#7FC64E', strata: '白垩系' },
  { slug: 'finance', name: '地方债与基建', short: '基建', color: '#F04028', strata: '二叠系' },
  { slug: 'welfare', name: '税收、社保与养老', short: '税收', color: '#CB8C37', strata: '泥盆系' },
  { slug: 'medicine', name: '医疗与医药', short: '医药', color: '#009270', strata: '奥陶系' },
  { slug: 'education', name: '教育', short: '教育', color: '#FFE619', strata: '新近系' },
  { slug: 'labor', name: '劳动、资本与平台', short: '劳动', color: '#FD9A52', strata: '古近系' },
  { slug: 'world', name: '世界与地缘', short: '世界', color: '#34B2C9', strata: '侏罗系' },
  { slug: 'culture', name: '历史、文化与文艺', short: '文化', color: '#812B92', strata: '三叠系' },
  { slug: 'media', name: '媒体、调查与法治', short: '媒体', color: '#B3E1B6', strata: '志留系' },
  { slug: 'future', name: '航天、能源与 AI', short: '未来', color: '#BD8CC3', strata: '上三叠统' },
] as const;
export type Slug = (typeof THEMES)[number]['slug'];
export const themeOf = (slug: string) => THEMES.find((t) => t.slug === slug);

/** 岩芯里的缺失层，原因以社区存档站的说明为准 */
export const GAPS = [
  { from: 590, to: 591, when: '2023 年 5 月', why: '账号禁言，未发布' },
  { from: 597, to: 645, when: '2023 年 5 月到 9 月', why: '编辑部进入“暑假状态”，暂停更新' },
  { from: 674, to: 676, when: '2023 年 11 月', why: '账号禁言，未发布' },
  { from: 687, to: 841, when: '2023 年 12 月到 2024 年 12 月', why: '账号处于“冷静期”，正片停了一年，只发过几期特别版' },
  { from: 948, to: 953, when: '2025 年 9 月', why: '第 947 期之后，B 站账号被封 15 天' },
  { from: 1076, to: 1121, when: '2026 年 7 月到 10 月', why: '暂停更新，存档站推测与第 1073、1074 期有关' },
];
