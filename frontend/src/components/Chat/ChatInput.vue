<template>
	<div class="border-t bg-surface-white p-4">
		<div class="flex gap-2 items-end">
			<div class="flex-1">
				<textarea
					v-model="messageText"
					@keydown.enter.exact.prevent="handleSend"
					@keydown.enter.shift.exact="handleNewLine"
					placeholder="Type your message... (Enter to send, Shift+Enter for new line)"
					class="w-full px-3 py-2 border border-outline-gray-2 rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-ink-purple-3 focus:border-transparent"
					rows="3"
					:disabled="disabled || isSending"
				></textarea>
				<div class="text-xs text-ink-gray-6 mt-1">
					{{ characterCount }} / {{ maxLength }} characters
				</div>
			</div>
			<Button
				@click="handleSend"
				:disabled="!canSend"
				:loading="isSending"
				variant="solid"
				class="mb-6"
			>
				<template #prefix>
					<svg
						class="w-4 h-4"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
						/>
					</svg>
				</template>
				Send
			</Button>
		</div>
	</div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { Button } from 'frappe-ui'

const props = defineProps({
	disabled: {
		type: Boolean,
		default: false,
	},
	isSending: {
		type: Boolean,
		default: false,
	},
	maxLength: {
		type: Number,
		default: 4000,
	},
})

const emit = defineEmits(['send'])

const messageText = ref('')

const characterCount = computed(() => messageText.value.length)

const canSend = computed(() => {
	return (
		!props.disabled &&
		!props.isSending &&
		messageText.value.trim().length > 0 &&
		messageText.value.length <= props.maxLength
	)
})

const handleSend = () => {
	if (canSend.value) {
		emit('send', messageText.value.trim())
		messageText.value = ''
	}
}

const handleNewLine = (event) => {
	// Allow default behavior for Shift+Enter (add new line)
}
</script>
