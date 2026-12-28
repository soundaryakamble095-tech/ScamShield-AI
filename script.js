const chatBox = document.getElementById("chat-box");
const input = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");

// Keep the same conversation ID in this browser tab
let sessionId = sessionStorage.getItem("scamshield_session");

if (!sessionId) {
    sessionId = crypto.randomUUID();
    sessionStorage.setItem("scamshield_session", sessionId);
}


// Display a message
function addMessage(message, sender) {

    const div = document.createElement("div");

    div.className = "message " + sender;

    // Use textContent to display text safely
    div.textContent = message;

    chatBox.appendChild(div);

    chatBox.scrollTop = chatBox.scrollHeight;
}


// Send message to backend
async function sendMessage() {

    const message = input.value.trim();

    if (!message) return;

    addMessage(message, "user");

    input.value = "";
    sendBtn.disabled = true;
    sendBtn.textContent = "Sending...";

    try {

        const response = await fetch("/chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: message,
                session_id: sessionId
            })

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.reply || "Server error");
        }

        addMessage(data.reply, "bot");

    } catch (error) {

        addMessage(
            "Unable to connect. Please try again. " + error.message,
            "bot"
        );

    } finally {

        sendBtn.disabled = false;
        sendBtn.textContent = "Send";
        input.focus();

    }
}


// Send button click
sendBtn.addEventListener("click", sendMessage);


// Enter key support
input.addEventListener("keydown", function(event) {

    if (event.key === "Enter") {
        sendMessage();
    }

});


// Quick suggestion buttons
function quickMessage(message) {
    input.value = message;
    sendMessage();
}


// Load saved conversation
async function loadHistory() {

    try {

        const response = await fetch(
            "/history/" + encodeURIComponent(sessionId)
        );

        const data = await response.json();

        if (data.messages && data.messages.length > 0) {

            chatBox.innerHTML = "";

            data.messages.forEach(item => {

                addMessage(
                    item.message,
                    item.role === "user" ? "user" : "bot"
                );

            });

        }

    } catch (error) {
        console.log("Could not load chat history.");
    }

}

loadHistory();