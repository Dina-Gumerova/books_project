const searchForm = document.querySelector('#search');
let timer, current;
async function searchRecipes() {
    current?.abort();
    current = new AbortController();
    const query = new URLSearchParams(new FormData(searchForm));
    const results = document.querySelector('#results');
    try {
        const response = await fetch('search/?' + query, {signal: current.signal});
        if (!response.ok) throw Error();
        results.innerHTML = await response.text();
    } catch (error) {
        if (error.name !== 'AbortError') results.textContent = 'Не удалось выполнить поиск.';
    }
}
searchForm.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(searchRecipes, 250);
});
searchForm.addEventListener('submit', event => {
    event.preventDefault();
    clearTimeout(timer);
    searchRecipes();
});
document.addEventListener('submit', event => {
    if (event.target.matches('.delete') && !confirm('Удалить рецепт?')) event.preventDefault();
});
