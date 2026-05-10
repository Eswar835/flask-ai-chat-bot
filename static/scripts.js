<script>
async function sendMessage() {

    const input = document.getElementById("user-input");
    const chatBody = document.getElementById("chat-body");

    const message = input.value.trim();
    if (!message) return;

    // Show user message
    chatBody.innerHTML += `
        <div class="chat-row user-row">
            <div class="chat-bubble user-bubble">${message}</div>
        </div>
    `;

    input.value = "";

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message })
        });

        const data = await response.json();

        chatBody.innerHTML += `
            <div class="chat-row bot-row">
                <div class="chat-bubble bot-bubble">${data.reply}</div>
            </div>
        `;

    } catch (error) {
        chatBody.innerHTML += `
            <div class="chat-row bot-row">
                <div class="chat-bubble bot-bubble">
                    Error connecting to server
                </div>
            </div>
        `;
    }

    chatBody.scrollTop = chatBody.scrollHeight;
}
</script>