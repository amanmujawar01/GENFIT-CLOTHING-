
document.addEventListener("keydown", function(event) {

    // Shift + P shortcut
    if (event.shiftKey && event.code === "KeyP") {

        event.preventDefault();

        // Open Admin Login page
        window.location.replace("/admin-login");

    }

});
