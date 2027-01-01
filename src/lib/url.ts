const base = import.meta.env.BASE_URL.replace(/\/$/, '');
/** 站内地址：补上部署的子路径；页面地址补末尾斜杠，免得静态托管多跳转一次 */
/** 单期页的地址：正片用期号，其他栏目去掉“501-600”这种分段 */
export const epPath = (id: string) => `/ep/${id.replace(/^main\/[\d-]+\/(\d+)$/, '$1').replace(/\/\d+-\d+(?=\/)/, '')}`;
export const url = (p: string) => base + p.replace(/^(\/[^.?#]*[^/.?#])(?=$|[?#])/, '$1/');
