importScripts("runtime/pyodide.js");
const root = new URL("runtime/", self.location.href).href;
function sync(py, read) {
    return new Promise((ok, fail) => py.FS.syncfs(read, error => error ? fail(error) : ok()));
}
async function initialize() {
    const [py, app, script] = await Promise.all([
        loadPyodide({indexURL: root}),
        fetch("app.zip").then(r => r.arrayBuffer()),
        fetch("bridge.py").then(r => r.text())
    ]);
    await py.loadPackage(["sqlite3", "ssl", "hashlib", "lzma"]);
    py.unpackArchive(new Uint8Array(app), "zip");
    py.FS.mkdir("/store");
    let persistent = true;
    try {
        py.FS.mount(py.FS.filesystems.IDBFS, {}, "/store");
        await sync(py, true);
    } catch (error) {
        persistent = false;
    }
    py.runPython(script);
    const handle = py.globals.get("request_page");
    return async function(item) {
        const output = JSON.parse(handle(JSON.stringify(item)));
        if (persistent && (item.method === "POST" || item.id === 1)) {
            try { await sync(py, false); } catch { persistent = false; }
        }
        postMessage({id: item.id, persistent, ...output});
    };
}
const handler = initialize();
let queue = Promise.resolve();
onmessage = ({data}) => {
    queue = queue.then(async () => (await handler)(data)).catch(error => {
        console.error(error);
        postMessage({id:data.id, error:true});
    });
};
