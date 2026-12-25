const $ = (id) => document.getElementById(id),
  esc = (x) =>
    String(x ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;"),
  pct = (x) => (x == null ? "—" : (100 * x).toFixed(2) + "%"),
  num = (x) => (x == null ? "—" : x.toFixed(4));
let rows = [],
  mode = 0,
  cur = "SIM-TEST-0002",
  obj,
  seq = 0,
  report;
async function call(path, data) {
  let r = await fetch(
    "/api/v1/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!r.ok)
    throw Error(
      r.status === 409
        ? "记录已更新，请刷新页面后重试"
        : "请求失败，请检查输入与本地服务",
    );
  return r.json();
}
function tag(x) {
  return (
    '<span class="tag ' +
    esc(x) +
    '">' +
    esc(x === "REVIEW" ? "待复核" : x) +
    "</span>"
  );
}
function filters() {
  $("filters").innerHTML = [
    "全部",
    "冲突",
    "待复核",
    "误报",
    "漏报",
    "已回填",
    "OK",
    "NG",
  ]
    .map(
      (x, i) =>
        '<button class="' +
        (mode === i ? "on" : "") +
        '" onclick="mode=' +
        i +
        ';filters()">' +
        x +
        "</button>",
    )
    .join("");
  let list = rows.filter(
    (r) =>
      [
        true,
        r.conflict_detected,
        r.pending,
        r.error === "FP",
        r.error === "FN",
        r.reviewed,
        r.quality_status === "OK",
        r.quality_status === "NG",
      ][mode] &&
      (r.inspection_id + " " + r.product_id)
        .toLowerCase()
        .includes($("query").value.trim().toLowerCase()),
  );
  $("count").textContent = list.length + " 组";
  $("queue").innerHTML =
    list
      .map(
        (r) =>
          '<button class="row ' +
          (cur === r.inspection_id ? "on" : "") +
          '" data-id="' +
          esc(r.inspection_id) +
          '"><div class="line"><b>' +
          esc(r.inspection_id) +
          "</b>" +
          tag(r.quality_status) +
          "</div><small>" +
          (r.pairing_type === "real" ? "已登记" : "模拟") +
          " · " +
          (r.conflict_detected ? "模态冲突" : "无冲突") +
          (r.error ? " · 拼接" + (r.error === "FN" ? "漏报" : "误报") : "") +
          " · " +
          (r.reviewed
            ? "回填 " + r.reviewed
            : r.pending
              ? "待复核"
              : "已判定") +
          "</small></button>",
      )
      .join("") || "<p>未找到事件</p>";
  if (!list.some((r) => r.inspection_id === cur)) {
    $("queue").scrollTop = 0;
    select(list[0]?.inspection_id);
  }
}
$("queue").onclick = (e) => {
  let r = e.target.closest(".row");
  if (r) select(r.dataset.id);
};
$("query").oninput = filters;
function signal(x, title, media) {
  if (!x) return '<div class="card"><h3>' + title + " · 缺失</h3></div>";
  return (
    '<div class="card"><div class="line"><h3>' +
    title +
    "</h3>" +
    tag(x.status) +
    "</div><small>" +
    esc(x.result_id) +
    "　/　" +
    esc(x.model_version) +
    "</small>" +
    media +
    '<div class="figs">' +
    [
      ["异常分数", num(x.score)],
      ["判定阈值", num(x.threshold)],
      ["置信度", x.confidence == null ? "拒识" : pct(x.confidence)],
    ]
      .map(([k, v]) => "<div><small>" + k + "</small><b>" + v + "</b></div>")
      .join("") +
    "</div></div>"
  );
}
async function select(id) {
  let n = ++seq;
  cur = id;
  document
    .querySelectorAll(".row")
    .forEach((el) => el.classList.toggle("on", el.dataset.id === id));
  if (!id) {
    $("detail").innerHTML = '<div class="card">请调整筛选条件</div>';
    return;
  }
  $("detail").textContent = "正在读取事件…";
  let d = await call("events/" + id);
  if (n !== seq) return;
  obj = d;
  let x = d.raw,
    m = x.measurement,
    h = d.history,
    w = d.weighted,
    src = "/api/v1/media/" + id + "/",
    last = h.at(-1);
  let img = d.has_media
    ? '<div class="media"><img alt="原图离线" src="' + src + 'visual"></div>'
    : "<p>外部结果 · 查阅来源</p>";
  let audio = d.has_media
    ? '<div class="media wave" id="wave"></div><audio controls preload="metadata" src="' +
      src +
      'audio"></audio>'
    : "<p>外部结果 · 查阅来源</p>";
  $("detail").innerHTML =
    '<div class="card summary"><div class="line"><h2>' +
    esc(id) +
    "</h2>" +
    tag(d.quality_status) +
    '<button class="primary" id="fill">填写复核</button></div><small>' +
    esc(x.product_id) +
    "　/　" +
    esc(x.batch_id) +
    "　/　" +
    (x.pairing_type === "real" ? "真实登记" : "模拟时钟") +
    " " +
    esc(x.timestamp) +
    "</small><p>" +
    esc(d.rule) +
    "　·　" +
    esc(d.review_reason || "无冲突，无需复核") +
    "</p><small>" +
    esc(d.rule_version) +
    "　｜　" +
    (last
      ? "人工结论 " + esc(last.conclusion) + " · " + esc(last.reviewer)
      : d.manual_review || d.error
        ? "待人工复核"
        : "暂无人工记录") +
    '</small></div><div class="grid">' +
    signal(x.visual, "视觉检测", img) +
    signal(x.audio, "音频检测", audio) +
    '</div><div class="card"><div class="line"><h3>关键尺寸</h3>' +
    tag(d.measurement_status) +
    "<b>" +
    (m ? m.measured_mm.toFixed(3) + " mm" : "未知") +
    "</b></div>" +
    (m
      ? "<small>公差带 " +
        m.tolerance_min_mm +
        " – " +
        m.tolerance_max_mm +
        " mm　·　" +
        (m.model_version === "fixture-v1"
          ? "固定模拟值，非实测"
          : esc(m.source)) +
        "</small>"
      : "") +
    '</div><div class="card"><div class="line"><h3>融合依据</h3><small>实验分数不覆盖规则</small></div><p>' +
    (w
      ? "置信加权 " +
        num(w.score) +
        "　视觉 " +
        pct(w.visual_weight) +
        " / 音频 " +
        pct(w.audio_weight)
      : "无有效加权分数") +
    "</p>" +
    (d.has_media
      ? "<p>特征拼接 " +
        num(d.feature_score) +
        "　阈值 " +
        num(report.results.concat.test.threshold) +
        "　预测 " +
        (d.feature_prediction ? "NG" : "OK") +
        "　模拟标签 " +
        (d.target ? "NG" : "OK") +
        "　" +
        esc(d.attribution) +
        ' <button class="action" id="check">重新推理 ↗</button></p>'
      : "") +
    "<details><summary>事件原始 JSON 与来源</summary><pre>" +
    esc(JSON.stringify(d, null, 2)) +
    "</pre></details><h3>复核历史 · " +
    h.length +
    "</h3>" +
    h
      .map(
        (r) =>
          "<p>" +
          esc(
            [r.reviewer, r.conclusion, r.cause, r.note, r.stamp].join(" · "),
          ) +
          "</p>",
      )
      .join("") +
    "</div>";
  $("fill").onclick = () => {
    $("review").reset();
    $("error").textContent = "";
    $("ref").textContent = id + " · 原判 " + d.quality_status;
    $("modal").showModal();
  };
  if (!d.has_media) return;
  $("check").onclick = async (e) => {
    let button = e.target;
    let r = await call("infer/" + id);
    button.textContent = "复算 " + num(r.score);
  };
  try {
    let a = await call("wave/" + id);
    if (n === seq)
      $("wave").innerHTML = a.peaks
        .map((v) => '<i style="height:' + v * 100 + '%"></i>')
        .join("");
  } catch {
    if (n === seq) $("wave").textContent = "音频源离线";
  }
}
$("close").onclick = () => $("modal").close();
$("review").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await call("events/" + cur + "/review", {
      ...Object.fromEntries(new FormData(e.target)),
      revision: obj.history.length,
    });
    $("modal").close();
    await load();
  } catch (err) {
    $("error").textContent = err.message;
  }
};
async function load() {
  rows = await call("events");
  await select(cur);
  filters();
}
function switchPage(lab) {
  $("desk").hidden = lab;
  $("report").hidden = !lab;
  $("station").classList.toggle("on", !lab);
  $("lab").classList.toggle("on", lab);
}
$("station").onclick = () => switchPage(false);
$("lab").onclick = () => switchPage(true);
async function start() {
  report = await call("report");
  let titles = {
    visual: "视觉原分",
    audio: "音频原分",
    image_head: "视觉分类头",
    sound_head: "音频分类头",
    concat: "特征拼接",
    weighted: "置信加权",
    rule: "规则自动判定",
  };
  $("report").innerHTML =
    '<div class="card"><h2>同批留出对比 · 715 组模拟事件</h2><p>训练 2,265　/　验证 802　/　测试 715　·　' +
    report.conflicts +
    " 组冲突，" +
    report.review +
    ' 组规则送审</p><p>置信加权相对最佳视觉基线提升约 1.00 个 F1 百分点，未达到 3 个百分点。拼接模型出现 80 次误报、11 次漏报。以上均不能外推为真实产线效果。</p></div><div class="card"><table><thead><tr><th>方案</th><th>阈值</th><th>覆盖率</th><th>F1</th><th>AUROC</th><th>召回</th><th>误报</th><th>漏报</th></tr></thead><tbody>' +
    Object.entries(report.results)
      .map(([k, v]) => {
        let t = v.test;
        return (
          "<tr><td>" +
          titles[k] +
          "</td><td>" +
          (k === "rule" ? "分级规则" : num(t.threshold)) +
          "</td><td>" +
          pct(t.coverage) +
          '</td><td><i style="width:' +
          90 * t.f1 +
          'px"></i>' +
          pct(t.f1) +
          "</td><td>" +
          num(t.auroc) +
          "</td><td>" +
          pct(t.recall) +
          "</td><td>" +
          t.fp +
          "</td><td>" +
          t.fn +
          "</td></tr>"
        );
      })
      .join("") +
    '</tbody></table><p class="note">分类分数在验证集按模拟联合标签最大化 F1。规则沿用上游阈值，只统计无需复核的 128 组（含 11 组阳性），加权方案覆盖 712 组，不能与全量直接比较。误报和漏报筛选对应特征拼接。</p></div><div class="card"><h3>可追溯资料</h3><p class="links">' +
    Object.entries({
      pairs: "模拟配对清单",
      real: "真实清单（空）",
      scores: "逐条分数 CSV",
      errors: "拼接误判明细",
      reviews: "复核记录",
      golden: "黄金用例",
      tests: "pytest 日志",
    })
      .map(
        ([k, t]) =>
          '<a download="' +
          k +
          '.json" href="/api/v1/export/' +
          k +
          '">' +
          t +
          " ↓</a>",
      )
      .join("") +
    "</p><p>真实配对 M01 仅验证内存登记契约。模拟时钟和标称尺寸均为测试设定。</p></div>";
  await load();
}
start().catch((e) => ($("detail").textContent = e.message));
