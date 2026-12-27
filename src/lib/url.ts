const base = import.meta.env.BASE_URL.replace(/\/$/, '');
/** 站内地址：补上部署的子路径；页面地址补末尾斜杠，免得静态托管多跳转一次 */
export const url = (p: string) => base + p.replace(/^(\/[^.?#]*[^/.?#])(?=$|[?#])/, '$1/');
