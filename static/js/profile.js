
document.addEventListener("DOMContentLoaded", function () {

    // SHOW / HIDE PASSWORDS

    const toggleButtons = document.querySelectorAll(
        ".toggle-password"
    );

    toggleButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const fieldId = button.dataset.target;

            const passwordInput = document.getElementById(
                fieldId
            );

            if (!passwordInput) {
                return;
            }

            const showPassword =
                passwordInput.type === "password";

            passwordInput.type = showPassword
                ? "text"
                : "password";

            const icon = button.querySelector("i");

            icon.classList.toggle(
                "fa-eye",
                !showPassword
            );

            icon.classList.toggle(
                "fa-eye-slash",
                showPassword
            );

            button.setAttribute(
                "aria-label",
                showPassword
                    ? "Hide password"
                    : "Show password"
            );

            button.setAttribute(
                "aria-pressed",
                String(showPassword)
            );

        });

    });


    // PASSWORD VALIDATION

    const passwordForm = document.getElementById(
        "changePasswordForm"
    );

    if (!passwordForm) {
        return;
    }

    const currentPassword = document.getElementById(
        "securityCurrentPassword"
    );

    const newPassword = document.getElementById(
        "newPassword"
    );

    const confirmPassword = document.getElementById(
        "confirmPassword"
    );

    const lengthRule = document.getElementById(
        "passwordLengthRule"
    );

    const differentRule = document.getElementById(
        "passwordDifferentRule"
    );

    const matchRule = document.getElementById(
        "passwordMatchRule"
    );


    function updateRule(element, isValid) {

        element.classList.toggle(
            "valid",
            isValid
        );

        const icon = element.querySelector("i");

        icon.classList.toggle(
            "fa-circle",
            !isValid
        );

        icon.classList.toggle(
            "fa-circle-check",
            isValid
        );

    }


    function validatePasswords() {

        const oldValue = currentPassword.value;

        const newValue = newPassword.value;

        const confirmValue = confirmPassword.value;

        const passwordLength = Array.from(newValue).length;

        const validLength =
            passwordLength >= 8
            && passwordLength <= 128;

        const isDifferent =
            oldValue.length > 0
            && newValue.length > 0
            && newValue !== oldValue;

        const passwordsMatch =
            newValue.length > 0
            && newValue === confirmValue;


        updateRule(lengthRule, validLength);

        updateRule(differentRule, isDifferent);

        updateRule(matchRule, passwordsMatch);

        return (
            validLength
            && isDifferent
            && passwordsMatch
        );

    }


    [
        currentPassword,
        newPassword,
        confirmPassword
    ].forEach(function (input) {

        input.addEventListener(
            "input",
            validatePasswords
        );

    });


    passwordForm.addEventListener(
        "submit",
        function (event) {

            if (!validatePasswords()) {

                event.preventDefault();

                alert(
                    "Please make sure all password requirements are met."
                );

            }

        }
    );

    validatePasswords();

});
