(() => {
  'use strict';
  const en = {
    title: 'UnloadBench — Robotic unloading benchmark',
    description: 'UnloadBench is a closed-loop simulation benchmark for robotic truck unloading and pallet depalletizing. Explore its tasks, evaluation scripts, baseline, and robot configurations.',
    brandHome: 'UnloadBench home', navigation: 'Main navigation', language: 'Page language',
    referenceViews: 'Choose a reference render', size: 'Benchmark scale'
  };
  const zh = {
    title: 'UnloadBench — 机器人卸货基准评测',
    description: 'UnloadBench 是面向卡车、集装箱卸货与托盘拆垛的闭环仿真基准。了解评测任务、评分脚本、基线方法和机器人配置。',
    skip: '跳至正文', brandHome: 'UnloadBench 首页', navigation: '主导航', language: '页面语言',
    navBench: '基准概览', navEval: '评测方式', navAccess: '研究工具',
    heroKicker: '机器人研究 · 仿真基准', heroLine1: '机器人', heroLine2: '卸货', heroLine3: '基准评测',
    heroSummary: 'UnloadBench 在闭环仿真中评估机器人完成卡车卸货、集装箱卸货与托盘拆垛的表现。机器人仅凭自身的传感器观测和状态作出决策。',
    request: '查看公开代码', overview: '了解评测任务', viewLabel: '仿真参考画面',
    referenceViews: '选择仿真参考画面', dock: '装卸口视角', mast: '桅杆相机', cargo: '货物细节',
    size: '基准规模', taskFamilies: '类评测任务', tiers: '个难度等级', testScenes: '个独立测试场景', robots: '种机器人配置',
    scope: '评测任务', scopeLine1: '两类任务，', scopeLine2: '同一闭环。',
    scopeSummary: '算法选择抓取目标和运动方式，每次执行动作后重新观察场景。仿真器独立核验货物是否送达，并记录周围货物的位移与损伤。',
    taskA: '任务 A', taskB: '任务 B', truckTitle: '卡车与集装箱卸货',
    truckSummary: '移动机器人从车厢门口向内逐步卸货。随着货物移出，机器人能看见的表面和能触及的位置也随之改变。',
    palletTitle: '托盘拆垛', palletSummary: '拆垛工作站从托盘货垛上逐件取货。每一次抓取都会改变货物的暴露表面和堆叠支撑关系。',
    evalLabel: '评测方式', evalTitle: '怎样衡量一次作业？',
    ubsName: 'UnloadBench 综合得分', ubsSummary: '经核验的交付计入得分，扰动或损伤货物则会扣分。汇总排名时，各难度等级的权重相同。',
    ecphName: '每小时有效处理件数', ecphSummary: '有效吞吐量同时考虑机器人作业时间、处理受损货物的耗时，以及人工完成剩余工作量所需的时间。',
    auditName: '物理有效性', auditSummary: '仿真器在整个作业过程中检查机器人与货物的运动。一旦物理审查未通过，该次作业的两项指标均记为零。',
    collaboration: '研究工具', accessTitle: '上手使用', accessAccent: '公开工具。',
    accessSummary: '给作业记录打分、运行基线方法，并查看四款公开的机器人模型。可以先用仓库自带的示例记录运行评分命令。',
    sampleLabel: 'Python · 在仓库根目录运行', sampleResult: '合成示例输出',
    scoringGuide: '评分指南', baselineCode: '基线代码', robotModels: '机器人模型',
    quickstart: '查看快速入门', repo: '公开代码仓库',
    licenseHeading: '许可与署名',
    codeRights: '本次发布的项目原创代码采用 PolyForm Noncommercial 1.0.0 非商业许可证。', codeLicense: '仓库许可证',
    dataRights: '公开机型配置 JSON、合成示例记录和新编写的文档采用 CC BY-NC 4.0 许可。', dataLicense: '数据与文档许可证',
    thirdPartyRights: 'FANUC 机械臂描述与网格沿用 Apache 2.0 许可证。Barlow 字体采用 SIL 开放字体许可证 1.1。', modelNotices: '机型署名与声明', fontLicense: '字体许可证',
    credit: '三张仿真参考渲染图由 UnloadBench 作者提供，采用 CC BY 4.0 许可。图片已缩放以适应网页展示。', renderLicense: '渲染图许可证'
  };
  const images = {
    dock: {
      src: 'assets/dock.webp',
      en: ['Simulated dock view of a mobile unloading robot facing a wall of cartons inside a truck.', 'Isaac Sim reference render from the loading dock.'],
      'zh-CN': ['从装卸口向车厢内望去，一台移动卸货机器人面向堆叠的纸箱。', 'Isaac Sim 参考渲染，视点位于装卸口。']
    },
    mast: {
      src: 'assets/mast.webp',
      en: ['Simulated mast-camera image of tightly stacked cartons between the ribbed walls of a carrier.', 'Simulated RGB observation from the robot’s mast-mounted camera.'],
      'zh-CN': ['机器人桅杆相机正对密集堆叠的纸箱，两侧可见车厢波纹内壁。', '机器人桅杆相机在仿真中获取的 RGB 观测。']
    },
    cargo: {
      src: 'assets/cargo.webp',
      en: ['Close-up reference render of stacked cartons with labels, strapping and printed markings.', 'Rendered close-up of carton surfaces, labels, and strapping.'],
      'zh-CN': ['仿真特写展示堆叠的纸箱、贴签、捆扎带和印刷标记。', '纸箱表面、贴签与捆扎带的仿真渲染特写。']
    }
  };
  const labels = [...document.querySelectorAll('[data-text]')];
  for (const el of labels) en[el.dataset.text] = el.textContent;
  const ariaLabels = [...document.querySelectorAll('[data-aria]')];
  const guideLinks = [...document.querySelectorAll('[data-zh-file]')].map(link => ({
    link, en: link.href, 'zh-CN': 'https://github.com/senad-robotics/UnloadBench/blob/HEAD/' + link.dataset.zhFile
  }));
  const languages = [...document.querySelectorAll('[data-lang]')];
  const viewButtons = [...document.querySelectorAll('[data-view]')];
  const image = document.getElementById('reference-image');
  const caption = document.getElementById('reference-caption');
  const pageDescription = document.querySelector('meta[name="description"]');
  let language = 'en';
  let selectedView = 'dock';

  function normalize(value) {
    if (value === 'zh' || value === 'zh-CN' || value === 'zh-Hans') return 'zh-CN';
    if (value === 'en') return 'en';
    return null;
  }
  function updateReference() {
    const selection = images[selectedView];
    const [alt, description] = selection[language];
    if (image.getAttribute('src') !== selection.src) image.setAttribute('src', selection.src);
    image.alt = alt;
    caption.textContent = description;
    const selectedIndex = viewButtons.findIndex(button => button.dataset.view === selectedView);
    document.getElementById('view-index').textContent = String(selectedIndex + 1).padStart(2, '0') + ' / 03';
    for (const button of viewButtons) button.setAttribute('aria-pressed', String(button.dataset.view === selectedView));
  }
  function setLanguage(next) {
    language = next;
    const copy = next === 'en' ? en : zh;
    document.documentElement.lang = next;
    document.title = copy.title;
    pageDescription.content = copy.description;
    for (const guide of guideLinks) guide.link.href = guide[next];
    document.getElementById('quickstart-link').href = next === 'en'
      ? 'https://github.com/senad-robotics/UnloadBench#score-two-sample-episodes'
      : 'https://github.com/senad-robotics/UnloadBench/blob/HEAD/README.zh-CN.md#为两个示例回合评分';
    for (const el of labels) el.textContent = copy[el.dataset.text];
    for (const el of ariaLabels) el.setAttribute('aria-label', copy[el.dataset.aria]);
    for (const button of languages) button.setAttribute('aria-pressed', String(button.dataset.lang === next));
    updateReference();
  }
  for (const button of languages) {
    button.addEventListener('click', () => {
      setLanguage(button.dataset.lang);
      try { localStorage.setItem('unloadbench-language', language); } catch {}
      try {
        const location = new URL(window.location.href);
        location.searchParams.set('lang', language);
        history.replaceState(null, '', location);
      } catch {}
    });
  }
  for (const button of viewButtons) {
    button.addEventListener('click', () => {
      selectedView = button.dataset.view;
      updateReference();
    });
  }
  const urlLanguage = normalize(new URLSearchParams(window.location.search).get('lang'));
  let saved = null;
  try { saved = normalize(localStorage.getItem('unloadbench-language')); } catch {}
  setLanguage(urlLanguage || saved || 'en');
})();
