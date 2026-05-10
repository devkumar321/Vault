
// Invoice Discount Logic
function calculateDiscount(baseCellId, inputId, resultCellId) {

    const baseCell = document.getElementById(baseCellId);
    const input = document.getElementById(inputId);
    const resultCell = document.getElementById(resultCellId);

    if (!baseCell || !input || !resultCell) return;

    input.addEventListener("input", function () {

        const baseValue = parseFloat(baseCell.innerText) || 0;

        const discount = parseFloat(input.value) || 0;

        const finalValue = baseValue - discount;

        resultCell.innerText = finalValue.toFixed(2);

    });

}

document.addEventListener("DOMContentLoaded", function () {

    calculateDiscount(
        "partsTotal",
        "partsDiscount",
        "partsNetTotal"
    );

    calculateDiscount(
        "labourTotal",
        "labourDiscount",
        "labourNetTotal"
    );

    calculateDiscount(
        "workTotal",
        "workDiscount",
        "workNetTotal"
    );

});