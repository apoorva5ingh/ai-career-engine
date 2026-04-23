async function getCareer() {
    const query = document.getElementById("query").value;
    const resultDiv = document.getElementById("result");

    if (!query) {
        alert("Please enter a career!");
        return;
    }

    resultDiv.innerHTML = "Loading...";

    try {
        const response = await fetch(`http://127.0.0.1:8000/api/v1/career?query=${query}`);

        // 🔴 Handle API errors properly
        if (!response.ok) {
            resultDiv.innerHTML = "⚠️ Not Found";
            return;
        }

        const data = await response.json();

        // 🟢 SUCCESS → show data
        resultDiv.innerHTML = `<pre>${JSON.stringify(data, null, 2)}</pre>`;

        // 🧼 OPTIONAL: clear any old error box (if exists)
        const errorBox = document.getElementById("error");
        if (errorBox) errorBox.innerHTML = "";

    } catch (error) {
        resultDiv.innerHTML = "❌ Error connecting to backend";
    }
}