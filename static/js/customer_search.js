document.addEventListener("DOMContentLoaded", function(){

    const vehicleInput =
        document.getElementById("vehicle_number");

    vehicleInput.addEventListener(
        "change",
        async function(){

        const vehicleNo = this.value;

        const response = await fetch(
            `/search_customer?vehicle_number=${vehicleNo}`
        );

        const data = await response.json();

        if(data.found){

            document.getElementById(
                "customer_name"
            ).value = data.customer_name;

            document.getElementById(
                "mobile_number"
            ).value = data.mobile_number;

            document.getElementById(
                "vehicle_model"
            ).value = data.vehicle_model;

            document.getElementById(
                "chassis_number"
            ).value = data.chassis_number;

            document.getElementById(
                "address"
            ).value = data.address;

            document.getElementById(
                "gst_number"
            ).value = data.gst_number;

        }

    });

});