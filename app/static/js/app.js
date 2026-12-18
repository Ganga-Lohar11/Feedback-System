document.addEventListener("DOMContentLoaded", () => {
    const toggleBtn = document.getElementById("toggle-password-btn");
    const passwordInput = document.getElementById("password");

    if (toggleBtn && passwordInput) {
        toggleBtn.addEventListener("click", () => {
            const isHidden = passwordInput.type === "password";
            passwordInput.type = isHidden ? "text" : "password";
            toggleBtn.textContent = isHidden ? "Hide" : "Show";
        });
    }

    const feedbackForm = document.getElementById("participant-feedback-form");
    const feedbackAlert = document.getElementById("feedback-alert");
    const submitBtn = document.getElementById("submit-feedback-btn");

    if (feedbackForm && feedbackAlert && submitBtn) {
        feedbackForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            submitBtn.disabled = true;
            submitBtn.textContent = "Submitting...";

            const formData = new FormData(feedbackForm);
            const payload = {
                participant_name: formData.get("participant_name") || "Anonymous",
                topics_covered: formData.get("topics_covered"),
                resource_person_rating: Number(formData.get("resource_person_rating")),
                theory_and_hands_on: Number(formData.get("theory_and_hands_on")),
                exam_supportive: Number(formData.get("exam_supportive")),
                further_training_needed: formData.get("further_training_needed"),
                further_training_topic: formData.get("further_training_topic") || "",
                comments: formData.get("comments") || "",
            };

            try {
                const res = await fetch("/api/feedback", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });
                const data = await res.json();

                if (!res.ok) {
                    throw new Error(data.detail || "Unable to submit feedback.");
                }

                feedbackAlert.className = "alert alert-success";
                feedbackAlert.textContent = `Thank you! Your feedback (#${data.id}) has been submitted successfully.`;
                feedbackForm.reset();
                window.scrollTo({ top: 0, behavior: "smooth" });
            } catch (err) {
                feedbackAlert.className = "alert alert-error";
                feedbackAlert.textContent = err.message || "Submission failed. Please check all required fields.";
            } finally {
                submitBtn.disabled = false;
                submitBtn.textContent = "Submit Feedback";
            }
        });
    }
});
