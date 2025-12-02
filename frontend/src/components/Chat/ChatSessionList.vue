<template>
	<div class="flex flex-col h-full bg-surface-white border-r">
		<div class="p-4 border-b">
			<Button
				@click="$emit('create-session')"
				variant="solid"
				class="w-full"
			>
				<template #prefix>
					<Plus class="w-4 h-4" />
				</template>
				New Chat
			</Button>
		</div>

		<div class="flex-1 overflow-y-auto">
			<div
				v-if="sessions.length === 0"
				class="p-4 text-center text-ink-gray-6 text-sm"
			>
				No chat sessions yet. Start a new chat!
			</div>

			<div
				v-for="session in sessions"
				:key="session.name"
				@click="$emit('select-session', session.name)"
				class="p-3 border-b cursor-pointer hover:bg-surface-gray-1 transition-colors"
				:class="{
					'bg-ink-purple-1 border-l-4 border-l-ink-purple-5':
						session.name === currentSessionId,
				}"
			>
				<div class="flex items-start justify-between gap-2">
					<div class="flex-1 min-w-0">
						<div
							class="font-medium text-sm text-ink-gray-9 truncate"
						>
							{{ session.title || 'New Chat' }}
						</div>
						<div class="text-xs text-ink-gray-6 mt-1">
							{{ formatDate(session.modified_at) }}
						</div>
					</div>

					<button
						@click.stop="handleDelete(session.name)"
						class="flex-shrink-0 p-1 hover:bg-surface-gray-2 rounded transition-colors"
						:title="'Delete chat'"
					>
						<Trash2 class="w-4 h-4 text-ink-gray-6" />
					</button>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { Plus, Trash2 } from 'lucide-vue-next'

const props = defineProps({
	sessions: {
		type: Array,
		default: () => [],
	},
	currentSessionId: {
		type: String,
		default: null,
	},
})

const emit = defineEmits(['create-session', 'select-session', 'delete-session'])

const handleDelete = (sessionId) => {
	if (confirm('Are you sure you want to delete this chat session?')) {
		emit('delete-session', sessionId)
	}
}

const formatDate = (timestamp) => {
	if (!timestamp) return ''

	const date = new Date(timestamp)
	const now = new Date()
	const diff = now - date

	// If less than 1 hour ago
	if (diff < 3600000) {
		const minutes = Math.floor(diff / 60000)
		return `${minutes} min${minutes > 1 ? 's' : ''} ago`
	}

	// If today
	if (date.toDateString() === now.toDateString()) {
		return 'Today ' + date.toLocaleTimeString([], {
			hour: '2-digit',
			minute: '2-digit',
		})
	}

	// If yesterday
	const yesterday = new Date(now)
	yesterday.setDate(yesterday.getDate() - 1)
	if (date.toDateString() === yesterday.toDateString()) {
		return 'Yesterday'
	}

	// If this week
	if (diff < 604800000) {
		return date.toLocaleDateString([], { weekday: 'short' })
	}

	// Otherwise show date
	return date.toLocaleDateString([], {
		month: 'short',
		day: 'numeric',
	})
}
</script>
