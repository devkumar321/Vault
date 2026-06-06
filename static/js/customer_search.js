console.log("customer_search.js loaded successfully");
document.addEventListener("DOMContentLoaded", function () {

    const vehicleInput = document.getElementById("vehicle_number");

    console.log(vehicleInput);

    if (!vehicleInput) return;

        vehicleInput.addEventListener("blur", async function () {

        console.log("Blur event fired");

        const vehicleNo = this.value.trim().toUpperCase();

    if (!vehicleNo) return;

    try {
        const response = await fetch(
            `/search_customer?vehicle_number=${encodeURIComponent(vehicleNo)}`
        );

        const data = await response.json();

        if (data.found) {
            document.getElementById("customer_name").value =
                data.customer_name || "";

            document.getElementById("mobile_number").value =
                data.mobile_number || "";

            document.getElementById("vehicle_model").value =
                data.vehicle_model || "";

            document.getElementById("chassis_number").value =
                data.chassis_number || "";

            document.getElementById("address").value =
                data.address || "";

            document.getElementById("gst_number").value =
                data.gst_number || "";
        } else {
            const addCustomer = confirm(
                `Customer not found for vehicle number ${vehicleNo}.\n\nDo you want to add a new customer?`
            );

            if (addCustomer) {
                window.location.href =
                    `/add_customer?vehicle_number=${encodeURIComponent(vehicleNo)}`;
            }
        }

    } catch (error) {
        console.error(error);
        alert("Server connection error.");
    }
});

});