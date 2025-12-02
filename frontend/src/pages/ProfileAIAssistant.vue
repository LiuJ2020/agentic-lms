<template>
	<div class="flex h-[calc(100vh-300px)] mt-7 mb-10 border rounded-lg overflow-hidden">
		<!-- Session List Sidebar -->
		<div class="w-64 flex-shrink-0 hidden md:block">
			<ChatSessionList
				:sessions="chatStore.sessions"
				:current-session-id="chatStore.currentSessionId"
				@create-session="handleCreateSession"
				@select-session="handleSelectSession"
				@delete-session="handleDeleteSession"
			/>
		</div>

		<!-- Main Chat Area -->
		<div class="flex-1 flex flex-col bg-surface-white">
			<!-- Empty State -->
			<div
				v-if="!chatStore.currentSessionId"
				class="flex-1 flex flex-col items-center justify-center p-8 text-center"
			>
				<div class="mb-6">
					<div
						class="h-16 w-16 rounded-full bg-ink-purple-1 flex items-center justify-center mx-auto mb-4"
					>
						<svg
							class="w-8 h-8 text-ink-purple-7"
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
					<h3 class="text-xl font-semibold text-ink-gray-9 mb-2">
						AI Learning Assistant
					</h3>
					<p class="text-ink-gray-7 max-w-md">
						Start a conversation with your AI learning assistant. Ask
						questions about courses, get help with lessons, or explore
						learning topics.
					</p>
				</div>
				<Button
					@click="handleCreateSession"
					variant="solid"
					size="lg"
				>
					<template #prefix>
						<Plus class="w-5 h-5" />
					</template>
					Start New Chat
				</Button>
			</div>

			<!-- Chat Area -->
			<template v-else>
				<!-- Chat Header -->
				<div
					class="flex-shrink-0 p-4 border-b flex items-center justify-between"
				>
					<div class="flex items-center gap-3">
						<!-- Mobile menu button -->
						<button
							@click="showMobileSessions = !showMobileSessions"
							class="md:hidden p-2 hover:bg-surface-gray-1 rounded"
						>
							<Menu class="w-5 h-5" />
						</button>

						<div>
							<h2 class="font-semibold text-ink-gray-9">
								{{ chatStore.currentSession?.title || 'New Chat' }}
							</h2>
							<p class="text-xs text-ink-gray-6">
								AI Learning Assistant
							</p>
						</div>
					</div>

					<Button
						@click="handleCreateSession"
						variant="outline"
						size="sm"
					>
						<template #prefix>
							<Plus class="w-4 h-4" />
						</template>
						New
					</Button>
				</div>

				<!-- Messages Area -->
				<div
					ref="messagesContainer"
					class="flex-1 overflow-y-auto p-4 space-y-4"
				>
					<div
						v-if="chatStore.messagesResource.loading"
						class="flex items-center justify-center h-full"
					>
						<LoadingIndicator class="w-6 h-6 text-ink-purple-5" />
					</div>

					<div v-else-if="chatStore.messages.length === 0">
						<div class="text-center text-ink-gray-6 py-8">
							<p class="mb-4">
								No messages yet. Start the conversation!
							</p>
							<div class="grid grid-cols-1 md:grid-cols-2 gap-3 max-w-2xl mx-auto">
								<button
									v-for="suggestion in suggestions"
									:key="suggestion"
									@click="handleSuggestion(suggestion)"
									class="p-3 text-left border border-outline-gray-2 rounded-lg hover:bg-surface-gray-1 transition-colors"
								>
									<p class="text-sm text-ink-gray-8">
										{{ suggestion }}
									</p>
								</button>
							</div>
						</div>
					</div>

					<ChatMessage
						v-for="message in chatStore.messages"
						:key="message.name"
						:message="message"
						:user-image="$user.data?.user_image"
						:user-name="$user.data?.full_name"
						@edit="handleEditMessage"
						@delete="handleDeleteMessage"
					/>

					<!-- Sending indicator -->
					<div
						v-if="chatStore.isSending"
						class="flex gap-3 mb-4"
					>
						<div
							class="h-8 w-8 rounded-full bg-ink-purple-1 flex items-center justify-center flex-shrink-0"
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
						<div class="flex-1">
							<div class="rounded-lg px-4 py-2 bg-surface-gray-2">
								<LoadingIndicator class="w-4 h-4" />
							</div>
						</div>
					</div>
				</div>

				<!-- Input Area -->
				<ChatInput
					:disabled="!chatStore.currentSessionId"
					:is-sending="chatStore.isSending"
					@send="handleSendMessage"
				/>
			</template>
		</div>

		<!-- Mobile Sessions Drawer -->
		<div
			v-if="showMobileSessions"
			class="fixed inset-0 z-50 md:hidden"
		>
			<div
				@click="showMobileSessions = false"
				class="absolute inset-0 bg-black bg-opacity-50"
			></div>
			<div
				class="absolute left-0 top-0 bottom-0 w-64 bg-surface-white"
			>
				<ChatSessionList
					:sessions="chatStore.sessions"
					:current-session-id="chatStore.currentSessionId"
					@create-session="handleCreateSession"
					@select-session="handleSelectSession"
					@delete-session="handleDeleteSession"
				/>
			</div>
		</div>
	</div>
</template>

<script setup>
import { ref, inject, onMounted, nextTick, watch } from 'vue'
import { useChatStore } from '@/stores/chat'
import { Button, LoadingIndicator } from 'frappe-ui'
import { Plus, Menu } from 'lucide-vue-next'
import ChatMessage from '@/components/Chat/ChatMessage.vue'
import ChatInput from '@/components/Chat/ChatInput.vue'
import ChatSessionList from '@/components/Chat/ChatSessionList.vue'

const chatStore = useChatStore()
const $user = inject('$user')
const messagesContainer = ref(null)
const showMobileSessions = ref(false)

const suggestions = [
	'How do I get started with this course?',
	'Can you explain this concept in simple terms?',
	'What are the key topics I should focus on?',
	'Help me understand this lesson better',
]

onMounted(async () => {
	// Sessions are auto-loaded by the store
	// If there's a current session, load its messages
	if (chatStore.currentSessionId) {
		await chatStore.messagesResource.reload()
	}
})

// Auto-scroll to bottom when new messages arrive
watch(
	() => chatStore.messages.length,
	async () => {
		await nextTick()
		scrollToBottom()
	}
)

const scrollToBottom = () => {
	if (messagesContainer.value) {
		messagesContainer.value.scrollTop =
			messagesContainer.value.scrollHeight
	}
}

const handleCreateSession = async () => {
	try {
		await chatStore.createSession()
		showMobileSessions.value = false
	} catch (error) {
		console.error('Error creating session:', error)
	}
}

const handleSelectSession = async (sessionId) => {
	try {
		await chatStore.loadSession(sessionId)
		showMobileSessions.value = false
	} catch (error) {
		console.error('Error loading session:', error)
	}
}

const handleDeleteSession = async (sessionId) => {
	try {
		await chatStore.deleteSession(sessionId)
	} catch (error) {
		console.error('Error deleting session:', error)
	}
}

const handleSendMessage = async (messageText) => {
	try {
		await chatStore.sendMessage(messageText)
	} catch (error) {
		console.error('Error sending message:', error)
		// You might want to show a toast notification here
	}
}

const handleSuggestion = (suggestion) => {
	handleSendMessage(suggestion)
}

const handleEditMessage = async (messageId, newContent) => {
	try {
		await chatStore.editMessage(messageId, newContent)
	} catch (error) {
		console.error('Error editing message:', error)
		// You might want to show a toast notification here
	}
}

const handleDeleteMessage = async (messageId) => {
	try {
		await chatStore.deleteMessage(messageId)
	} catch (error) {
		console.error('Error deleting message:', error)
		// You might want to show a toast notification here
	}
}
</script>
