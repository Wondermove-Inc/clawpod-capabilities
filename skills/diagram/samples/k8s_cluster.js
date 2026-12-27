// 쿠버네티스 클러스터. node k8s_cluster.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '쿠버네티스 운영 구성',
  subtitle: '인그레스가 받은 요청을 서비스가 파드에 나누고, 부하에 따라 파드가 늘어난다',
  icons: 'k8s brand',
  parts: `
사용자 {icon:users}
클러스터 = 운영 클러스터 | v1.31 {type:cluster}
  Ingress | nginx {icon:k8s:ingress}
  ns shop = 네임스페이스 shop {icon:none}
    결제svc = 결제 서비스 | ClusterIP {icon:k8s:service}
    결제파드 = 결제 파드 | 2–6개 {icon:k8s:pod}
    주문svc = 주문 서비스 | ClusterIP {icon:k8s:service}
    주문파드 = 주문 파드 | 3–10개 {icon:k8s:pod}
    HPA | CPU 70% {icon:k8s:hpa}
  ns data = 네임스페이스 data {icon:none}
    PostgreSQL | StatefulSet {icon:k8s:statefulset}
    PVC | 100Gi {icon:k8s:pvc}
    Redis | 캐시 {icon:brand:redis}
  운영 = 네임스페이스 ops {strip, icon:none}
    Prometheus
    Grafana
    Argo CD {icon:brand:argo}
    Fluentd`,
  areas: `
  사용자  Ingress  결제svc  결제파드  PostgreSQL  PVC
  사용자  Ingress  주문svc  주문파드  PostgreSQL  PVC
  .       .        HPA      주문파드  Redis       .
  .       운영     운영     운영      운영        운영`,
  links: `
사용자 => Ingress: HTTPS
Ingress => 주문svc, 결제svc
주문svc => 주문파드
결제svc => 결제파드
HPA ..> 주문파드
주문파드 > Redis
주문파드 > PostgreSQL
결제파드 > PostgreSQL
PostgreSQL > PVC`,
};
if (require.main === module) draw(process.argv[2] || 'k8s_cluster', module.exports);
