
let userId = localStorage.getItem("user_id");

if (!userId) {
    userId = "U" + Date.now();
    localStorage.setItem("user_id", userId);
}

function sendEvent(eventType, product = null, showMessage = true) {

    const eventData = {
        user_id: userId,
        event: eventType,
        page: eventType === "page_view" ? "home" : null,
        product: product
    };

    fetch("/track", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(eventData)
    })
    .then(response => response.json())
    .then(data => {
        console.log("Event sent:", eventData);

        if (showMessage) {
            document.getElementById("message").innerText =
                "Activity tracked successfully!";
        }
    })
    .catch(error => {
        console.error("Error:", error);

        if (showMessage) {
            document.getElementById("message").innerText =
                "Unable to track activity.";
        }
    });
}

// Automatically track page visit without showing a message
sendEvent("page_view", null, false);

// Track product view
function viewProduct(product) {
    sendEvent("product_view", product);
}

// Track purchase
function buyProduct(product) {
    sendEvent("purchase", product);
}
