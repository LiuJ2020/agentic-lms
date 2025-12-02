import { defineStore } from 'pinia'
import { createResource } from 'frappe-ui'
import { ref, computed } from 'vue'

export const useChatStore = defineStore('lms-chat', () => {
	const currentSessionId = ref(null)
	const sessions = ref([])
	const messages = ref([])
	const isSending = ref(false)

	// Resource for creating a new chat session
	const createSessionResource = createResource({
		url: 'lms.lms.api.create_chat_session',
		onSuccess(data) {
			sessions.value.unshift(data)
			currentSessionId.value = data.name
		},
	})

	// Resource for fetching all sessions
	const sessionsResource = createResource({
		url: 'lms.lms.api.get_chat_sessions',
		auto: true,
		onSuccess(data) {
			sessions.value = data
		},
	})

	// Resource for fetching messages of current session
	const messagesResource = createResource({
		url: 'lms.lms.api.get_chat_messages',
		makeParams() {
			return {
				session_id: currentSessionId.value,
			}
		},
		onSuccess(data) {
			messages.value = data
		},
	})

	// Resource for sending a message
	const sendMessageResource = createResource({
		url: 'lms.lms.api.send_chat_message',
	})

	// Resource for deleting a session
	const deleteSessionResource = createResource({
		url: 'lms.lms.api.delete_chat_session',
	})

	// Resource for editing a message
	const editMessageResource = createResource({
		url: 'lms.lms.api.edit_chat_message',
	})

	// Resource for deleting a message
	const deleteMessageResource = createResource({
		url: 'lms.lms.api.delete_chat_message',
	})

	// Create a new chat session
	const createSession = async (title = null) => {
		await createSessionResource.submit({ title })
		if (currentSessionId.value) {
			await messagesResource.reload()
		}
	}

	// Load a specific session
	const loadSession = async (sessionId) => {
		currentSessionId.value = sessionId
		await messagesResource.reload()
	}

	// Send a message in the current session
	const sendMessage = async (messageText) => {
		if (!currentSessionId.value || !messageText.trim()) {
			return
		}

		isSending.value = true

		try {
			const result = await sendMessageResource.submit({
				session_id: currentSessionId.value,
				message: messageText,
			})

			// Add both messages to the local state
			if (result.user_message) {
				messages.value.push(result.user_message)
			}
			if (result.assistant_message) {
				messages.value.push(result.assistant_message)
			}

			// Update session modified time in the list
			const session = sessions.value.find(
				(s) => s.name === currentSessionId.value
			)
			if (session) {
				session.modified_at = result.assistant_message.timestamp
				// Update title if it was changed
				if (result.user_message) {
					sessionsResource.reload()
				}
			}
		} catch (error) {
			console.error('Error sending message:', error)
			throw error
		} finally {
			isSending.value = false
		}
	}

	// Delete a session
	const deleteSession = async (sessionId) => {
		await deleteSessionResource.submit({ session_id: sessionId })
		sessions.value = sessions.value.filter((s) => s.name !== sessionId)

		// If deleted session was current, clear current session
		if (currentSessionId.value === sessionId) {
			currentSessionId.value = null
			messages.value = []
		}
	}

	// Edit a message
	const editMessage = async (messageId, newContent) => {
		try {
			const result = await editMessageResource.submit({
				message_id: messageId,
				new_content: newContent,
			})

			// Update the message in local state
			const index = messages.value.findIndex((m) => m.name === messageId)
			if (index !== -1) {
				messages.value[index] = result
			}

			return result
		} catch (error) {
			console.error('Error editing message:', error)
			throw error
		}
	}

	// Delete a message
	const deleteMessage = async (messageId) => {
		try {
			await deleteMessageResource.submit({
				message_id: messageId,
			})

			// Remove the message from local state
			messages.value = messages.value.filter((m) => m.name !== messageId)
		} catch (error) {
			console.error('Error deleting message:', error)
			throw error
		}
	}

	// Reload sessions list
	const reloadSessions = () => {
		return sessionsResource.reload()
	}

	// Computed property for current session
	const currentSession = computed(() => {
		return sessions.value.find((s) => s.name === currentSessionId.value)
	})

	return {
		// State
		currentSessionId,
		sessions,
		messages,
		isSending,

		// Resources (for loading states)
		createSessionResource,
		sessionsResource,
		messagesResource,
		sendMessageResource,
		deleteSessionResource,
		editMessageResource,
		deleteMessageResource,

		// Computed
		currentSession,

		// Methods
		createSession,
		loadSession,
		sendMessage,
		deleteSession,
		editMessage,
		deleteMessage,
		reloadSessions,
	}
})
