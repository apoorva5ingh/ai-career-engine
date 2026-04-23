async function getCareer() {
    const query = document.getElementById("query").value;

    if (!query) {
        alert("Please enter a career!");
        return;
    }

    document.getElementById("result").innerHTML = "Loading...";

    try {
        const response = await fetch(`http://127.0.0.1:8000/api/v1/career?query=${query}`);
        const data = await response.json();

        document.getElementById("result").innerHTML =
            JSON.stringify(data, null, 2);

    } catch (error) {
        document.getElementById("result").innerHTML =
            "Error connecting to backend 😢";
    }
}