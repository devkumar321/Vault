

//  Spares search code
document.addEventListener("DOMContentLoaded", function () {

let searchBox = document.getElementById("searchBoxForSpare");
let resultsDiv = document.getElementById("searchResultsForSpare");
const serviceId = document.getElementById("serviceData")?.dataset.serviceId;

if (!searchBox) return;

searchBox.addEventListener("input", function() {

    let query = this.value.trim();

    if (query.length < 2) {
        resultsDiv.innerHTML = "";
        return;
    }

    fetch(`/search_spare?q=${query}&service_id=${ serviceId }`)
        .then(res => res.text())
        .then(html => {
            resultsDiv.innerHTML = html;   // ✅ ONLY THIS
        })
        .catch(err => console.error(err));

    });

});

//  Labour Search Code
const searchBox = document.getElementById("searchBoxForLabour");
const resultsDiv = document.getElementById("searchResultsForLabour");


searchBox.addEventListener("input", function () {
    const query = this.value;
    const serviceId = document.getElementById("serviceData")?.dataset.serviceId;

    if (query.length === 0) {
        resultsDiv.innerHTML = "";
        return;
    }

    fetch(`/search_labour?q=${query}&service_id=${serviceId}`)
        .then(response => response.text())
        .then(data => {
            resultsDiv.innerHTML = data;
        });
});


// Additional Works Search Code
document.addEventListener("DOMContentLoaded", function () {

    const searchBox = document.getElementById("searchBoxForOSW");
    const resultsDiv = document.getElementById("searchResultsForOSW");

    if (!searchBox) return;

    const serviceId = document
        .getElementById("oswSection")
        .dataset.serviceId;

    searchBox.addEventListener("input", function () {

        const query = this.value;

        if (query.length < 2) {
            resultsDiv.innerHTML = "";
            return;
        }

        fetch(`/search_os_work?q=${query}&service_id=${serviceId}`)
            .then(res => res.text())
            .then(html => {
                resultsDiv.innerHTML = html;
            });

    });

});