// Product icons of cloud vendors, fetched from the vendor's own download the first time they are needed and kept in ~/.cache/diagram-icons.
// None of them is part of this skill. Terms (read 2026-12): AWS and Azure allow them in architecture diagrams and documents; Google offers its set for the same use;
// Kubernetes: Apache-2.0 or CC-BY-4.0; Simple Icons: CC0 (the marks stay their owners'). Without network, or for a name not found, the drawing uses its own line icons.
const fs = require('fs'), path = require('path'), os = require('os');
const { run, unzip } = require('./files.js');
const HOME = process.env.DIAGRAM_ICONS || path.join(os.homedir(), '.cache', 'diagram-icons');
const SETS = {
  aws: { page: 'https://aws.amazon.com/architecture/icons/', zip: /https?:\/\/[^"'\s]*Icon-package[^"'\s]*\.zip/i, want: /^(?!__MACOSX).*\/(Arch_[^/]*_64|Res_[^/]*_48(_Light)?)\.svg$/, name: (f) => f.replace(/^.*\/(Arch|Res)_/, '').replace(/_(64|48)(_Light)?\.svg$/, '') },
  azure: { page: 'https://learn.microsoft.com/en-us/azure/architecture/icons/', zip: /https?:\/\/[^"'\s]*Azure_Public_Service_Icons[^"'\s]*\.zip/i, want: /Icons\/.*\.svg$/, name: (f) => f.replace(/^.*icon-service-/, '').replace(/\.svg$/, '') },
  gcp: { zips: ['https://services.google.com/fh/files/misc/google-cloud-legacy-icons.zip', 'https://services.google.com/fh/files/misc/core-products-icons.zip', 'https://services.google.com/fh/files/misc/category-icons.zip'], want: /^(?!__MACOSX).*[^.]\.svg$/, name: (f) => f.replace(/^.*\//, '').replace(/(-512-color.*)?\.svg$/, '') },
};
// names people write -> names in the vendor's set
const AWS = [[/^(application load balancer|alb)$/, 'elasticloadbalancingapplicationloadbalancer'], [/^(network load balancer|nlb)$/, 'elasticloadbalancingnetworkloadbalancer'], [/^(elb|로드 ?밸런서|부하 ?분산.*)$/, 'elasticloadbalancing'], [/^nat( ?(gateway|gw|게이트웨이))?$/, 'vpcnatgateway'], [/^(internet gateway|igw|인터넷 ?게이트웨이)$/, 'vpcinternetgateway'], [/^(vpc )?(endpoint|엔드포인트)s?$/, 'vpcendpoints'], [/^s3|simple storage/, 'simplestorageservice'], [/^sqs|simple queue/, 'simplequeueservice'], [/^sns|simple notification/, 'simplenotificationservice'], [/^ses$|^simple email/, 'simpleemailservice'], [/^eks/, 'elastickubernetesservice'], [/^ecs/, 'elasticcontainerservice'], [/^ecr/, 'elasticcontainerregistry'], [/^ebs/, 'elasticblockstore'], [/^efs/, 'efs'], [/^kms/, 'keymanagementservice'], [/^iam( |$)/, 'identityandaccessmanagement'], [/^acm/, 'certificatemanager'], [/^msk/, 'managedstreamingforapachekafka'], [/^mwaa/, 'managedworkflowsforapacheairflow'], [/^dms/, 'databasemigrationservice'], [/^drs/, 'elasticdisasterrecovery'], [/^tgw|transit gateway/, 'transitgateway'], [/^route ?53/, 'route53'], [/^ssm/, 'systemsmanager'], [/^opensearch/, 'opensearchservice'], [/^guardduty/, 'guardduty'], [/^cloudwatch/, 'cloudwatch'], [/^asg/, 'autoscaling'], [/^rds/, 'rds'], [/^elasticache/, 'elasticache'], [/^(vgw|vpn ?(게이트웨이|gateway))/, 'vpcvpngateway'], [/^(고객 게이트웨이|customer gateway|cgw)/, 'vpccustomergateway'], [/^ec2$/, 'ec2'], [/^waf/, 'waf'], [/^vpn$/, 'sitetositevpn'], [/^dx$/, 'directconnect'], [/^aurora/, 'aurora'], [/^vpc$/, 'virtualprivatecloud'], [/^quicksight/, 'quick']];
const AZURE = [[/^aks/, 'kubernetesservices'], [/^app service/, 'appservices'], [/^sql (database|db)|^azure sql$/, 'sqldatabase'], [/^cosmos/, 'cosmosdb'], [/^(functions?|함수)/, 'functionapps'], [/^front ?door/, 'frontdoorandcdnprofiles'], [/^app(lication)? gateway/, 'applicationgateways'], [/^load balancer/, 'loadbalancers'], [/^key vault/, 'keyvaults'], [/^(storage( accounts?)?|blob( storage)?)$/, 'storageaccounts'], [/^(virtual network|vnet)/, 'virtualnetworks'], [/^(vm|virtual machine)s?$/, 'virtualmachine'], [/^redis|^cache for redis/, 'cacheredis'], [/^(entra id|ad|active directory)$/, 'entraidprotection'], [/^firewall$/, 'firewalls'], [/^monitor$/, 'monitor'], [/^synapse/, 'synapseanalytics'], [/^event grid$/, 'eventgridtopics'], [/^container apps?$/, 'containerappsenvironments'], [/^data factory$/, 'datafactories'], [/^dns$/, 'dnszones'], [/^acr|container registry/, 'containerregistries'], [/^service bus/, 'servicebus'], [/^event hub/, 'eventhubs'], [/^openai/, 'openai'], [/^ai search|cognitive search/, 'cognitivesearch'], [/^expressroute/, 'expressroutecircuits'], [/^vpn/, 'virtualnetworkgateways'], [/^bastion$/, 'bastions'], [/^api management|^apim/, 'apimanagementservices'], [/^log analytics/, 'loganalyticsworkspaces'], [/^application insights/, 'applicationinsights']];
const GCP = [[/^gke/, 'gke'], [/^gce/, 'computeengine'], [/^gcs|^cloud storage/, 'cloudstorage'], [/^pub ?\/?sub/, 'pubsub'], [/^(cloud )?(load balanc|lb)/, 'cloudloadbalancing'], [/^vertex/, 'vertexai'], [/^(cloud )?spanner/, 'cloudspanner'], [/^memorystore/, 'memorystore'], [/^iam/, 'identityandaccessmanagement'], [/^kms/, 'keymanagementservice'], [/^vpc/, 'virtualprivatecloud']];
const K8S = [[/^(pod|파드)/, 'pod'], [/^(deployments?|deploy|디플로이먼트)/, 'deploy'], [/^(service|서비스|svc)$/, 'svc'], [/^(ingress|인그레스)/, 'ing'], [/^(statefulsets?|sts)/, 'sts'], [/^(daemonset|ds)/, 'ds'], [/^(configmap|cm)/, 'cm'], [/^secrets?/, 'secret'], [/^(pvc)/, 'pvc'], [/^(pv)( |$)/, 'pv'], [/^storageclass/, 'sc'], [/^hpa/, 'hpa'], [/^cronjob/, 'cronjob'], [/^job/, 'job'], [/^(namespace|네임스페이스)/, 'ns'], [/^(networkpolicy|netpol)/, 'netpol'], [/^(api ?server)/, 'control-plane/api'], [/^etcd/, 'infra/etcd'], [/^(control[ -]?plane|컨트롤 플레인|마스터)/, 'infra/control-plane'], [/^(node|노드|워커)/, 'infra/node'], [/^scheduler/, 'control-plane/sched'], [/^controller( manager)?/, 'control-plane/c-m'], [/^kubelet/, 'control-plane/kubelet'], [/^kube-?proxy/, 'control-plane/k-proxy']];
const ALIAS = { aws: AWS, azure: AZURE, gcp: GCP }, bare = (s) => String(s).toLowerCase().replace(/^(amazon|aws|azure|google|microsoft)[\s\-_]+/, '').trim(), key = (s) => bare(s).replace(/[^a-z0-9]/g, '').replace(/^(amazon|aws|azure)(?=.{3})/, '');
let dead = null; // no way out to the network: said once, nothing else is tried in this run
const get = (url, bin) => { if (dead) throw new Error(dead); try { return run('curl', ['-fsSL', '--connect-timeout', '5', '-m', bin ? '150' : '20', '-A', 'Mozilla/5.0', url], { encoding: bin ? 'buffer' : 'utf8' }); } catch (e) { if (!/\(22\)/.test(e.message)) dead = String(e.message).split('\n')[0]; throw e; } };

const index = {}, off = {};
/** Names and files of a set; the first time it is downloaded (AWS 14 MB, Azure 1 MB, Google 3 MB). */
function set(v) {
  if (index[v] || off[v]) return index[v]; const dir = path.join(HOME, v), list = path.join(dir, 'index.json');
  try {
    if (!fs.existsSync(list)) {
      const s = SETS[v], urls = s.zips || [(s.zip.exec(get(s.page)) || [])[0]], idx = {}; if (!urls[0]) throw new Error('download link not found'); fs.mkdirSync(dir, { recursive: true });
      for (const u of urls) for (const [f, d] of Object.entries(unzip(get(u, true), s.want))) { const n = s.name(f), k = key(n); if (!k) continue; idx[k] = n; fs.writeFileSync(path.join(dir, `${k}.svg`), d); }
      fs.writeFileSync(list, JSON.stringify(idx));
    }
    return (index[v] = JSON.parse(fs.readFileSync(list, 'utf8')));
  } catch (e) { off[v] = String(e.message || e).split('\n')[0]; return undefined; }
}
/** One file from a web address, kept in the cache. */
function one(url, file) { const f = path.join(HOME, file); if (fs.existsSync(f)) return f; if (off[url]) return null; try { const d = get(url); if (!/<svg/i.test(d)) throw new Error('no svg'); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, d); return f; } catch (e) { off[url] = 1; return null; } }

// the short names people use for marks whose title is longer
const BRAND = { kafka: 'apachekafka', airflow: 'apacheairflow', spark: 'apachespark', hadoop: 'apachehadoop', tomcat: 'apachetomcat', flink: 'apacheflink', cassandra: 'apachecassandra', solr: 'apachesolr', maven: 'apachemaven', httpd: 'apache', 'argo cd': 'argo', argocd: 'argo', postgres: 'postgresql', mongo: 'mongodb', elastic: 'elasticsearch', k8s: 'kubernetes', node: 'nodedotjs', nodejs: 'nodedotjs', nextjs: 'nextdotjs', golang: 'go', kakao: 'kakaotalk', 카카오톡: 'kakaotalk', 카카오: 'kakao', 네이버: 'naver', 라인: 'line', 슬랙: 'slack', 유튜브: 'youtube', 인스타그램: 'instagram', 페이스북: 'facebook' };
/** The mark's slug for a name, looked up in the public list that is fetched once: names of the drawing never leave this machine. */
function brands(name) {
  const f = path.join(HOME, 'brand', 'slugs.json'); if (!index.brand && !off.brand) try { if (!fs.existsSync(f)) { const l = [...get('https://raw.githubusercontent.com/simple-icons/simple-icons/develop/slugs.md').matchAll(/^\|\s*`(.+?)`\s*\|\s*`(\S+?)`\s*\|/gm)].map((m) => [m[1].toLowerCase(), m[2]]); if (l.length < 100) throw new Error('no list of marks'); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, JSON.stringify(Object.fromEntries(l))); } index.brand = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { off.brand = String(e.message || e).split('\n')[0]; }
  if (!index.brand) return null; const n = String(name).trim().toLowerCase().replace(/\s+v?\d[\d.]*$/, ''), slugs = index.brand.all || (index.brand.all = new Set(Object.values(index.brand).filter((x) => typeof x === 'string'))), al = Object.hasOwn(BRAND, n) ? BRAND[n] : null; return al && slugs.has(al) ? al : typeof index.brand[n] === 'string' ? index.brand[n] : slugs.has(n) ? n : null;
}

/** The entry whose pattern covers a whole word: 'Service' is not 'Service Bus', 'ses' not 'session'. whole: nothing but a number or a letter may follow ('파드 2', 'Pod A'). */
const alias = (list, low, whole) => list.find(([re]) => { const m = re.exec(low), rest = m && low.slice(m.index + m[0].length); return m && (whole ? /^\s*(\d*|[a-z])$/.test(rest) : !/^[a-z]/.test(rest)); });
// everyday words that are product names too: only with the vendor in front ('AWS Batch', 'Azure Firewall')
const EVERYDAY = new Set('server servers database db app apps web website client clients user users cache search queue storage file files image images code config batch monitor monitoring backup connect support dashboard power alert alerts device devices group groups job jobs log logs service services gateway firewall subnet nat module host hosts disk disks internet mobile browser table tables tag tags template templates branch build builds error guide location media metrics policy workflow scheduler security compliance information language learn download controls activate forecast transform artifact proton lex kendra quick table connections workspaces resources'.split(' '));

/** SVG file of a product, or null. find('aws', 'Amazon Aurora'), find('k8s', 'pod'), find('brand', 'redis'). */
function find(v, name, strict) {
  const low = bare(name).replace(/\s+/g, ' ');
  if (v === 'k8s') { const m = alias(K8S, low, true); if (!m) return null; const [a, b] = m[1].split('/'), dir = b ? (a === 'infra' ? 'infrastructure_components' : 'control_plane_components') : 'resources'; return one(`https://raw.githubusercontent.com/kubernetes/community/main/icons/svg/${dir}/${dir.startsWith('control') ? 'labeled' : 'unlabeled'}/${b || a}.svg`, `k8s/${b || a}.svg`); }
  if (v === 'brand') { const slug = brands(name); return slug ? one(`https://cdn.simpleicons.org/${slug}`, `brand/${slug}.svg`) : null; }
  if (!SETS[v]) return null; const idx = set(v); if (!idx) return null;
  if (strict && EVERYDAY.has(low) && !/^(amazon|aws|azure|google|microsoft)[\s\-_]/i.test(name)) return null; // a wrong picture says more than none, so only the exact name or a known short one counts
  const al = alias(ALIAS[v], low), k = al ? al[1] : key(name), hit = [k, `${k}s`, k.replace(/s$/, '')].find((q) => q.length > 1 && Object.hasOwn(idx, q)) || (al ? Object.keys(idx).filter((n) => n.startsWith(k)).sort((a, b) => a.length - b.length)[0] : null);
  return hit ? path.join(HOME, v, `${hit}.svg`) : null;
}
/** SVG file -> PNG beside it: Office and every viewer show the same picture. Many at once, because each start of the browser takes a second. */
function pngs(files, px = 256) {
  const todo = [...new Set(files.filter(Boolean))].filter((f) => !fs.existsSync(f.replace(/\.svg$/, '.png'))); if (!todo.length) return;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dgi-')), chrome = process.env.CHROMIUM || 'chromium', cols = 8, rows = Math.ceil(todo.length / cols);
  try {
    fs.writeFileSync(`${tmp}/a.html`, `<style>body{margin:0;width:${cols * px}px;display:flex;flex-wrap:wrap}img{width:${px}px;height:${px}px;object-fit:contain}</style>${todo.map((f) => `<img src="data:image/svg+xml;base64,${fs.readFileSync(f).toString('base64')}">`).join('')}`);
    run(chrome, ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--default-background-color=00000000', `--user-data-dir=${tmp}/u`, `--window-size=${cols * px},${rows * px}`, `--screenshot=${tmp}/a.png`, `file://${tmp}/a.html`]);
    run('convert', [`${tmp}/a.png`, '-crop', `${px}x${px}`, '+repage', `${tmp}/p-%d.png`]); todo.forEach((f, i) => { const p = `${tmp}/p-${i}.png`; fs.copyFileSync(fs.existsSync(p) ? p : `${tmp}/p.png`, f.replace(/\.svg$/, '.png')); });
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}
/** [{ name, icon }] -> PNG file or null for each. sets: 'aws', 'aws k8s brand' … tried in this order; an icon 'aws:Lambda' names set and product itself. */
function icons(parts, sets) {
  const order = String(sets || '').split(/[\s,]+/).filter((v) => SETS[v] || v === 'k8s' || v === 'brand');
  const got = parts.map(({ name, icon }) => { const m = /^(aws|azure|gcp|k8s|brand):\s*(.+)$/.exec(icon || ''); if (m) return find(m[1], m[2]); if (icon) return null; for (const v of order) { const f = find(v, String(name).split(/[\n(]/)[0].trim(), true); if (f) return f; } return null; });
  try { pngs(got); } catch (e) { off.png = String(e.message).split('\n')[0]; }
  return got.map((f) => (f && fs.existsSync(f.replace(/\.svg$/, '.png')) ? f.replace(/\.svg$/, '.png') : null));
}
module.exports = { icons, find, off, HOME };
