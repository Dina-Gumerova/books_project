const worker = new Worker("worker.js");
const notice = document.querySelector("#status");
const page = document.querySelector("#page");
let id = 0, path = "/", timer, lastQuery = 0;
const pending = new Map();
function failed() {
    notice.textContent = "Не удалось загрузить данные. Обновите страницу или откройте start.cmd на компьютере.";
    page.querySelector("progress")?.remove();
}
worker.onerror = failed;
worker.onmessage = ({data}) => {
    const resolve = pending.get(data.id);
    pending.delete(data.id);
    if (data.error) failed();
    else notice.textContent = data.persistent ? "Данные сохраняются только в этом браузере." : "Данные сохраняются до закрытия страницы.";
    resolve(data);
};
function request(path, method = "GET", data = {}, extra = {}) {
    return new Promise(resolve => {
        pending.set(++id, resolve);
        worker.postMessage({id, path, method, data, ...extra});
    });
}
async function show(...args) {
    clearTimeout(timer);
    lastQuery++;
    const result = await request(...args);
    if (result.error) return;
    if (result.file) {
        const link = document.createElement('a');
        link.href = URL.createObjectURL(new Blob([result.file], {type:'application/xml'}));
        link.download = args[0].startsWith('/files/') ? args[0].split('/').filter(Boolean).pop() : 'recipe.xml';
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 5000);
        return;
    }
    path = result.path;
    const doc = new DOMParser().parseFromString(result.html, "text/html");
    doc.querySelectorAll("script").forEach(script => script.remove());
    page.replaceChildren(doc.querySelector("main"));
    window.scrollTo(0,0);
}
page.addEventListener("click", e => {
    const a = e.target.closest("a");
    if (!a) return;
    e.preventDefault();
    const href = a.getAttribute("href");
    show(href.startsWith("?") ? "/" + href : href);
});
async function search(form) {
    const qid = ++lastQuery;
    const result = await request("/search/?" + new URLSearchParams(new FormData(form)));
    if (!result.error && qid === lastQuery) document.querySelector("#results").innerHTML = result.html;
}
page.addEventListener("input", e => {
    if (e.target.form?.id !== "search") return;
    clearTimeout(timer);
    timer = setTimeout(() => search(e.target.form), 250);
});
page.addEventListener("submit", async e => {
    e.preventDefault();
    const form = e.target;
    if (form.id === "search") return search(form);
    if (form.matches(".delete") && !confirm("Удалить рецепт?")) return;
    const data = Object.fromEntries(new FormData(form));
    const extra = {};
    if (data.file) {
        if (data.file.size > 1048576) {
            notice.textContent = "Размер файла не должен превышать 1 МБ.";
            return;
        }
        extra.file = data.file.name;
        extra.content = await new Promise(resolve => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(",")[1]);
            reader.readAsDataURL(data.file);
        });
        delete data.file;
        data.action = "upload";
    }
    await show(form.getAttribute("action") || path, "POST", data, extra);
});
show("/");
