function startQuizTimer(seconds) {
    let remaining = Math.max(0, Number(seconds));
    let interval = null;
    const timer = document.getElementById("timer");
    const form = document.getElementById("quiz-form");

    function updateTimer() {
        const minutes = Math.floor(remaining / 60);
        const seconds = remaining % 60;

        timer.textContent =
            String(minutes).padStart(2, "0") + ":" +
            String(seconds).padStart(2, "0");

        if (remaining <= 0) {
            clearInterval(interval);
            form.requestSubmit();
            return;
        }

        remaining--;
    }

    updateTimer();

    interval = setInterval(updateTimer, 1000);
}
