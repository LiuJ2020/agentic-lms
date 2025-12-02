<template>
	<div
		class="flex gap-3 mb-4"
		:class="{ 'flex-row-reverse': isUser }"
	>
		<div class="flex-shrink-0">
			<UserAvatar
				v-if="isUser"
				:user="{ user_image: userImage, full_name: userName }"
				class="h-8 w-8"
			/>
			<div
				v-else
				class="h-8 w-8 rounded-full bg-ink-purple-1 flex items-center justify-center"
			>
				<svg
					class="w-5 h-5 text-ink-purple-7"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
					/>
				</svg>
			</div>
		</div>

		<div
			class="flex-1 max-w-[80%]"
			:class="{ 'flex justify-end': isUser }"
		>
			<div class="group relative">
				<div
					class="rounded-lg px-4 py-2"
					:class="
						isUser
							? 'bg-ink-purple-1 text-ink-gray-9'
							: 'bg-surface-gray-2 text-ink-gray-9'
					"
				>
					<!-- Editing mode -->
					<div v-if="isEditing && isUser" class="space-y-2">
						<textarea
							v-model="editedContent"
							class="w-full px-2 py-1 border border-outline-gray-2 rounded resize-none focus:outline-none focus:ring-2 focus:ring-ink-purple-3"
							rows="3"
						></textarea>
						<div class="flex gap-2 justify-end">
							<button
								@click="cancelEdit"
								class="px-3 py-1 text-sm text-ink-gray-7 hover:text-ink-gray-9"
							>
								Cancel
							</button>
							<button
								@click="saveEdit"
								class="px-3 py-1 text-sm bg-ink-purple-5 text-white rounded hover:bg-ink-purple-6"
							>
								Save
							</button>
						</div>
					</div>

					<!-- Display mode -->
					<template v-else>
						<div
							v-if="isUser"
							class="whitespace-pre-wrap break-words"
						>
							{{ message.content }}
						</div>
						<div
							v-else
							v-html="formattedContent"
							class="prose prose-sm max-w-none prose-p:my-2 prose-ul:my-2 prose-ol:my-2 prose-li:my-0"
						></div>

						<div class="flex items-center gap-2 mt-1">
							<div
								class="text-xs opacity-60 flex-1"
								:class="{ 'text-right': isUser }"
							>
								{{ formatTime(message.timestamp) }}
							</div>

							<!-- Action buttons for user messages -->
							<div
								v-if="isUser && !isEditing"
								class="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
							>
								<button
									@click="startEdit"
									class="p-1 hover:bg-surface-gray-2 rounded transition-colors"
									title="Edit message"
								>
									<Edit2 class="w-3 h-3" />
								</button>
								<button
									@click="deleteMessage"
									class="p-1 hover:bg-surface-gray-2 rounded transition-colors"
									title="Delete message"
								>
									<Trash2 class="w-3 h-3" />
								</button>
							</div>
						</div>
					</template>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, ref } from 'vue'
import UserAvatar from '@/components/UserAvatar.vue'
import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'
import { Edit2, Trash2 } from 'lucide-vue-next'

const md = new MarkdownIt({
	html: false,
	linkify: true,
	breaks: true,
})

const props = defineProps({
	message: {
		type: Object,
		required: true,
	},
	userImage: {
		type: String,
		default: '',
	},
	userName: {
		type: String,
		default: 'User',
	},
})

const emit = defineEmits(['edit', 'delete'])

const isUser = computed(() => props.message.role === 'user')
const isEditing = ref(false)
const editedContent = ref('')

const formattedContent = computed(() => {
	if (isUser.value) {
		return props.message.content
	}
	// Render markdown for assistant messages
	const rendered = md.render(props.message.content)
	return DOMPurify.sanitize(rendered)
})

const startEdit = () => {
	isEditing.value = true
	editedContent.value = props.message.content
}

const cancelEdit = () => {
	isEditing.value = false
	editedContent.value = ''
}

const saveEdit = () => {
	if (editedContent.value.trim()) {
		emit('edit', props.message.name, editedContent.value.trim())
		isEditing.value = false
	}
}

const deleteMessage = () => {
	if (confirm('Are you sure you want to delete this message?')) {
		emit('delete', props.message.name)
	}
}

const formatTime = (timestamp) => {
	if (!timestamp) return ''
	const date = new Date(timestamp)
	const now = new Date()
	const diff = now - date

	// If less than 1 minute ago
	if (diff < 60000) {
		return 'Just now'
	}

	// If less than 1 hour ago
	if (diff < 3600000) {
		const minutes = Math.floor(diff / 60000)
		return `${minutes} min${minutes > 1 ? 's' : ''} ago`
	}

	// If today
	if (date.toDateString() === now.toDateString()) {
		return date.toLocaleTimeString([], {
			hour: '2-digit',
			minute: '2-digit',
		})
	}

	// Otherwise show date
	return date.toLocaleDateString([], {
		month: 'short',
		day: 'numeric',
		hour: '2-digit',
		minute: '2-digit',
	})
}
</script>
