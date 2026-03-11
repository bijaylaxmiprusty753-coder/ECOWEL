function sendMessage() {

    let inputField = document.getElementById("user-input");
    let message = inputField.value;

    if (message.trim() === "") return;

    let chatBox = document.getElementById("chat-box");

    // Add user message
    chatBox.innerHTML += `
        <div class="chat-message user-message">
            ${message}
        </div>
    `;

    inputField.value = "";

    fetch("/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ message: message })
    })
        .then(response => response.json())
        .then(data => {

            chatBox.innerHTML += `
            <div class="chat-message bot-message">
                ${data.reply}
            </div>
        `;

            chatBox.scrollTop = chatBox.scrollHeight;
        });
}
