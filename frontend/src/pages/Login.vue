<template>
	<div class="login-shell flex h-dvh flex-col overflow-y-auto bg-white dark:bg-gray-900">
		<div
			class="relative flex flex-1 items-center justify-center overflow-hidden bg-white px-6 py-10 dark:bg-gray-900 sm:px-8"
		>
			<!-- Ambient wash: two soft blurred blobs drifting very slowly. Decoration only. -->
			<div class="login-blob login-blob-a" aria-hidden="true" />
			<div class="login-blob login-blob-b" aria-hidden="true" />
			<!-- Finance icons drifting in the background: decoration only, kept to the
      edges so they never sit behind the form. -->
			<span
				v-for="(ic, i) in floatingIcons"
				:key="i"
				class="login-float"
				:class="ic.cls"
				:style="{
					left: ic.x,
					top: ic.y,
					'--s': ic.size + 'px',
					'--dur': ic.dur + 's',
					'--delay': ic.delay + 's',
				}"
				aria-hidden="true"
			>
				<span v-if="ic.glyph" class="login-float-glyph">{{ ic.glyph }}</span>
				<FeatherIcon v-else :name="ic.name" class="h-full w-full" />
			</span>
			<div class="relative w-full max-w-sm">
				<div class="mb-8 flex flex-col items-center gap-3 text-center">
					<img
						:src="brandingResource.data?.app_logo || defaultAppIcon"
						class="login-logo-in h-14 object-contain sm:h-16"
					/>
					<span
						style="--d: 100ms"
						class="login-step login-app-name text-xl tracking-tight text-gray-900 dark:text-gray-100"
					>
						{{ brandingResource.data?.app_title || "Budget & MIS" }}
					</span>
				</div>
				<h1
					class="login-step text-center text-2xl font-semibold text-gray-900 dark:text-gray-100"
					style="--d: 160ms"
				>
					Welcome back
				</h1>
				<p
					class="login-step mt-1 text-center text-sm text-gray-500 dark:text-gray-400"
					style="--d: 220ms"
				>
					Sign in to continue to the
					{{ brandingResource.data?.app_title || "Budget & MIS" }} system.
				</p>

				<!-- Step 2: a 2FA-enabled account lands here instead of /home right
        after submitting usr/pwd - twoFactor.verification is set the moment
        loginResource's response carries a tmp_id (see session.js), and
        stays set until confirmOtpResource's own success clears it. -->
				<div class="login-step" style="--d: 280ms">
					<Transition name="login-swap" mode="out-in">
						<form
							v-if="twoFactor.verification"
							class="login-form mt-8 flex flex-col gap-5 bg-white dark:bg-gray-900 sm:rounded-2xl sm:border sm:p-7 sm:shadow-lg sm:shadow-gray-200/60 sm:dark:shadow-none"
							:class="[
								shake && 'login-form-shake',
								confirmOtpResource.error
									? 'sm:border-red-300 sm:dark:border-red-800'
									: 'sm:border-gray-200 sm:dark:border-gray-800',
							]"
							@submit.prevent="submitOtp"
							@animationend="shake = false"
						>
							<button
								type="button"
								class="-mb-1 flex items-center gap-1 self-start text-xs text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
								@click="backToCredentials"
							>
								<FeatherIcon name="arrow-left" class="h-3.5 w-3.5" />
								Back
							</button>
							<p class="text-sm text-gray-600 dark:text-gray-400">
								{{ twoFactor.verification.prompt }}
							</p>
							<FormControl
								type="text"
								label="Verification code"
								v-model="otp"
								autocomplete="one-time-code"
								inputmode="numeric"
								required
								@update:modelValue="clearOtpError"
							/>
							<ErrorMessage :message="confirmOtpResource.error" />
							<Button
								variant="solid"
								theme="gray"
								:loading="confirmOtpResource.loading"
								type="submit"
								size="lg"
							>
								Verify
							</Button>
							<button
								type="button"
								class="text-xs text-gray-500 hover:text-gray-700 hover:underline disabled:cursor-not-allowed disabled:opacity-50 dark:text-gray-400 dark:hover:text-gray-200"
								:disabled="loginResource.loading"
								@click="resendCode"
							>
								Didn't get a code? Resend
							</button>
						</form>

						<form
							v-else
							class="login-form mt-8 flex flex-col gap-5 bg-white dark:bg-gray-900 sm:rounded-2xl sm:border sm:p-7 sm:shadow-lg sm:shadow-gray-200/60 sm:dark:shadow-none"
							:class="[
								shake && 'login-form-shake',
								loginResource.loading && 'login-busy',
								loginResource.error
									? 'sm:border-red-300 sm:dark:border-red-800'
									: 'sm:border-gray-200 sm:dark:border-gray-800',
							]"
							@submit.prevent="submit"
							@animationend="shake = false"
						>
							<div class="login-field-in" style="animation-delay: 60ms">
								<FormControl
									type="text"
									label="Email"
									v-model="email"
									autocomplete="username"
									inputmode="email"
									autocapitalize="none"
									autocorrect="off"
									spellcheck="false"
									enterkeyhint="next"
									required
									@update:modelValue="clearError"
								>
									<template #prefix>
										<FeatherIcon name="mail" class="h-4 w-4 text-gray-400" />
									</template>
								</FormControl>
							</div>
							<div class="login-field-in" style="animation-delay: 140ms">
								<FormControl
									:type="showPassword ? 'text' : 'password'"
									label="Password"
									v-model="password"
									autocomplete="current-password"
									enterkeyhint="go"
									required
									@update:modelValue="clearError"
								>
									<template #prefix>
										<FeatherIcon name="lock" class="h-4 w-4 text-gray-400" />
									</template>
									<template #suffix>
										<button
											type="button"
											tabindex="-1"
											class="flex h-full items-center text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
											@click="showPassword = !showPassword"
										>
											<FeatherIcon
												:name="showPassword ? 'eye-off' : 'eye'"
												class="h-4 w-4"
											/>
										</button>
									</template>
								</FormControl>
								<button
									type="button"
									class="mt-1.5 text-xs text-gray-500 hover:text-gray-700 hover:underline dark:text-gray-400 dark:hover:text-gray-200"
									@click="openForgotPassword"
								>
									Forgot password?
								</button>
							</div>
							<ErrorMessage :message="loginResource.error" />
							<Button
								variant="solid"
								theme="gray"
								:loading="loginResource.loading"
								type="submit"
								size="md"
								class="login-submit-btn group !bg-fc-blue-mid hover:!bg-fc-blue-dark"
							>
								<span class="flex items-center justify-center gap-1.5">
									Sign In
									<FeatherIcon
										name="arrow-right"
										class="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5"
									/>
								</span>
							</Button>

							<template v-if="ssoProviders.length">
								<div class="flex items-center gap-3">
									<span class="h-px flex-1 bg-gray-200 dark:bg-gray-800" />
									<span class="text-xs text-gray-400 dark:text-gray-500"
										>or</span
									>
									<span class="h-px flex-1 bg-gray-200 dark:bg-gray-800" />
								</div>
								<div class="flex flex-col gap-2">
									<a
										v-for="provider in ssoProviders"
										:key="provider.name"
										:href="provider.auth_url"
										class="login-sso-btn flex items-center justify-center gap-2 select-none rounded-lg border border-gray-200 bg-white px-4 py-3 text-sm font-medium text-gray-700 transition dark:border-gray-800 dark:bg-gray-900 dark:text-gray-200 dark:hover:bg-gray-800"
									>
										<span
											v-if="provider.icon"
											class="h-4 w-4 flex-shrink-0"
											v-html="provider.icon"
										/>
										Sign in with {{ provider.provider_name }}
									</a>
								</div>
							</template>
						</form>
					</Transition>
				</div>
			</div>
		</div>

		<Dialog v-model="showForgotPassword" :options="{ title: 'Reset Password' }">
			<template #body-content>
				<p class="mb-4 text-sm text-gray-500 dark:text-gray-400">
					Enter your email and we'll send you a link to reset your password.
				</p>
				<FormControl
					type="text"
					label="Email"
					v-model="resetEmail"
					autocomplete="username"
					required
				/>
				<ErrorMessage class="mt-3" :message="resetError" />
				<p v-if="resetSent" class="mt-3 text-sm text-green-600 dark:text-green-400">
					If that email is registered with us, a reset link is on its way. Please check
					your inbox.
				</p>
			</template>
			<template #actions>
				<Button
					variant="solid"
					theme="gray"
					:loading="resetLoading"
					class="w-full"
					@click="submitForgotPassword"
				>
					Send reset link
				</Button>
			</template>
		</Dialog>
	</div>
</template>

<style scoped>
/* Respect the notch / home indicator (viewport-fit=cover is set in index.html). */
.login-shell {
	padding-top: env(safe-area-inset-top, 0px);
	padding-bottom: env(safe-area-inset-bottom, 0px);
}

/* One calm entrance: a short rise + fade, logo first. */
.login-step {
	opacity: 0;
	animation: login-rise 0.55s cubic-bezier(0.22, 1, 0.36, 1) var(--d, 280ms) forwards;
}
/* Logo: a soft spring pop, the first thing to land. */
.login-logo-in {
	opacity: 0;
	animation: login-pop 0.7s cubic-bezier(0.34, 1.4, 0.64, 1) forwards;
}
@keyframes login-pop {
	from {
		opacity: 0;
		transform: scale(0.85) translateY(6px);
	}
	to {
		opacity: 1;
		transform: scale(1) translateY(0);
	}
}

/* Ambient blobs */
.login-blob {
	position: absolute;
	border-radius: 9999px;
	filter: blur(70px);
	pointer-events: none;
	opacity: 0.55;
}
.login-blob-a {
	width: 22rem;
	height: 22rem;
	top: -6rem;
	right: -5rem;
	background: rgb(30 95 168 / 0.14);
	animation: login-drift 16s ease-in-out infinite;
}
.login-blob-b {
	width: 20rem;
	height: 20rem;
	bottom: -7rem;
	left: -6rem;
	background: rgb(251 146 60 / 0.12);
	animation: login-drift 20s ease-in-out -8s infinite;
}
@keyframes login-drift {
	0%,
	100% {
		transform: translate(0, 0) scale(1);
	}
	50% {
		transform: translate(-24px, 28px) scale(1.08);
	}
}

/* Floating finance icons */
.login-float {
	position: absolute;
	width: var(--s, 32px);
	height: var(--s, 32px);
	color: #1e5fa8;
	opacity: 0;
	pointer-events: none;
	animation: login-float-in 1s ease-out 0.4s forwards,
		login-float-drift var(--dur, 10s) ease-in-out var(--delay, 0s) infinite;
}
.login-float-glyph {
	display: block;
	font-size: var(--s);
	line-height: 1;
	font-weight: 700;
}
@keyframes login-float-in {
	to {
		opacity: 0.14;
	}
}
@keyframes login-float-drift {
	0%,
	100% {
		transform: translate(0, 0) rotate(-4deg);
	}
	50% {
		transform: translate(8px, -18px) rotate(6deg);
	}
}
:global(.dark) .login-float {
	color: #93c5fd;
}

/* Switching between password and 2FA steps */
.login-swap-enter-active,
.login-swap-leave-active {
	transition: opacity 180ms ease, transform 180ms ease;
}
.login-swap-enter-from {
	opacity: 0;
	transform: translateX(12px);
}
.login-swap-leave-to {
	opacity: 0;
	transform: translateX(-12px);
}

/* While signing in, soften the form so the spinner on the button is the focus. */
.login-form {
	transition: opacity 200ms ease;
}
.login-busy {
	opacity: 0.7;
	pointer-events: none;
}
.login-field-in {
	opacity: 0;
	animation: login-rise 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

/* frappe-ui's text-size utilities carry their own weight, so a plain
font-bold loses to them; a dedicated class sidesteps the cascade fight. */
.login-app-name {
	font-weight: 700;
}

@keyframes login-rise {
	from {
		opacity: 0;
		transform: translateY(8px);
	}
	to {
		opacity: 1;
		transform: translateY(0);
	}
}

/* Press feedback on touch and mouse alike (:active), hover only where a
real pointer exists, so nothing sticks after a tap. */
:deep(.login-submit-btn),
.login-sso-btn {
	transition: transform 120ms cubic-bezier(0.22, 1, 0.36, 1), background-color 120ms ease;
}
:deep(.login-submit-btn:active),
.login-sso-btn:active {
	transform: scale(0.98);
}
@media (hover: hover) and (pointer: fine) {
	.login-sso-btn:hover {
		border-color: rgb(30 95 168 / 0.4);
	}
}

/* Invalid credentials: a short horizontal shake. */
.login-form-shake {
	animation: login-form-shake 0.4s ease-in-out;
}
@keyframes login-form-shake {
	10%,
	90% {
		transform: translateX(-1px);
	}
	20%,
	80% {
		transform: translateX(2px);
	}
	30%,
	50%,
	70% {
		transform: translateX(-4px);
	}
	40%,
	60% {
		transform: translateX(4px);
	}
}

@media (prefers-reduced-motion: reduce) {
	.login-step,
	.login-logo-in,
	.login-field-in {
		animation: none;
		opacity: 1;
	}
	.login-blob {
		animation: none;
	}
	.login-float {
		animation: none;
		opacity: 0.12;
	}
	.login-swap-enter-active,
	.login-swap-leave-active {
		transition: none;
	}
	.login-form-shake {
		animation: none;
	}
	:deep(.login-submit-btn:active),
	.login-sso-btn:active {
		transform: none;
	}
}
</style>

<script setup>
import { ref, watch, onMounted } from "vue";
import {
	FormControl,
	Button,
	ErrorMessage,
	Dialog,
	FeatherIcon,
	call,
	createResource,
} from "frappe-ui";
import {
	loginResource,
	confirmOtpResource,
	twoFactor,
	resendOtp,
	cancelTwoFactor,
} from "@/data/session";
import { brandingResource, defaultAppIcon } from "@/data/branding";

// Background finance icons (x/y are % of the page; the middle band is left clear
// for the form). Feather has no rupee glyph, so that one is text.
const floatingIcons = [
	{ name: "trending-up", x: "6%", y: "14%", size: 34, dur: 9, delay: 0 },
	{ glyph: "₹", x: "16%", y: "70%", size: 38, dur: 11, delay: -3 },
	{ name: "pie-chart", x: "9%", y: "42%", size: 30, dur: 10, delay: -5 },
	{ name: "bar-chart-2", x: "86%", y: "62%", size: 36, dur: 12, delay: -2 },
	{ name: "credit-card", x: "78%", y: "84%", size: 32, dur: 9, delay: -6 },
	{ name: "percent", x: "88%", y: "18%", size: 28, dur: 10, delay: -4 },
	{ name: "dollar-sign", x: "74%", y: "8%", size: 30, dur: 13, delay: -7 },
	{ name: "activity", x: "28%", y: "88%", size: 30, dur: 11, delay: -1, cls: "hidden sm:block" },
	{ name: "briefcase", x: "24%", y: "8%", size: 28, dur: 12, delay: -8, cls: "hidden sm:block" },
];

const email = ref("");
const password = ref("");
const showPassword = ref(false);
const shake = ref(false);
const otp = ref("");

// Invalid credentials should read as a rejection, not a quiet text update -
// shake the form once the failed request settles. Watching .error (rather
// than an onError callback on the shared resource) keeps this purely a
// page-level presentation concern; the resource itself stays a plain
// createResource reusable anywhere else without dragging animation state
// along with it. Covers both the credentials form (loginResource) and the
// OTP form (confirmOtpResource) - whichever is visible owns the shake.
watch(
	() => loginResource.error,
	(error) => {
		if (error) shake.value = true;
	}
);
watch(
	() => confirmOtpResource.error,
	(error) => {
		if (error) shake.value = true;
	}
);

function clearError() {
	loginResource.error = null;
}

// Trimmed only at submit time, not on every keystroke via v-model - a
// pasted credential often carries a stray leading/trailing space (copied
// from an email, a chat message, a password manager's clipboard entry),
// which Frappe's login compares byte-for-byte and silently rejects as
// wrong. Trimming while typing would be actively wrong instead: it'd fight
// a user who legitimately types a trailing space mid-edit. Only the outer
// whitespace is stripped either way - a real space in the middle of an
// email local-part or password stays intact.
function submit() {
	loginResource.submit({ email: email.value.trim(), password: password.value.trim() });
}

function clearOtpError() {
	confirmOtpResource.error = null;
}

function submitOtp() {
	confirmOtpResource.submit({ otp: otp.value.trim() });
}

function backToCredentials() {
	cancelTwoFactor();
	otp.value = "";
}

function resendCode() {
	otp.value = "";
	confirmOtpResource.error = null;
	resendOtp(email.value.trim(), password.value.trim());
}

// SSO providers (Social Login Key records with enable_social_login=1 and a
// usable client_id/client_secret/base_url) - fetched once on mount via
// budget_mis.api.sso.get_sso_providers (the JSON-API equivalent of frappe/www/
// login.py's own context.provider_logins, which only renders through
// server-side Jinja and isn't callable from this Vue SPA). Each provider's
// auth_url is a ready-to-navigate-to OAuth authorize URL - clicking it is
// a plain link, not a submit, since the next step is a full-page redirect
// to the provider and back.
const ssoProviders = ref([]);
const ssoProvidersResource = createResource({
	url: "budget_mis.api.sso.get_sso_providers",
	// The app lives under /budget-mis: a bare "/home" is the site root's
	// /home, which doesn't exist, so SSO landed on "Page not found".
	makeParams: () => ({ redirect_to: "/budget-mis/home" }),
	onSuccess(data) {
		ssoProviders.value = Array.isArray(data) ? data : [];
	},
});
onMounted(() => {
	ssoProvidersResource.fetch();
});

const showForgotPassword = ref(false);
const resetEmail = ref("");
const resetError = ref(null);
const resetSent = ref(false);
const resetLoading = ref(false);

function openForgotPassword() {
	resetEmail.value = email.value;
	resetError.value = null;
	resetSent.value = false;
	showForgotPassword.value = true;
}

async function submitForgotPassword() {
	const user = resetEmail.value.trim();
	if (!user) return;
	resetLoading.value = true;
	resetError.value = null;
	resetSent.value = false;
	try {
		await call("frappe.core.doctype.user.user.reset_password", { user });
		resetSent.value = true;
	} catch (e) {
		resetError.value = e;
	} finally {
		resetLoading.value = false;
	}
}
</script>
