/**
 * useSocketChat composable
 *
 * Manages a singleton socket.io-client connection for real-time chat.
 * The socket is lazily created on first use and stays alive for the app
 * session. All component-level callbacks are stored as reactive refs so
 * they can be replaced without reconnecting.
 *
 * Socket events (server → client):
 *   message_saved  — the persisted user message row
 *   message_chunk  — a streaming text chunk  { chunk: string }
 *   message_done   — the full persisted assistant message row
 *   message_error  — error payload            { message: string }
 *
 * Client → server:
 *   send_message   — { session_id: string, message: string }
 */

import { ref, readonly } from 'vue'
import { io, type Socket } from 'socket.io-client'
import type { Message } from '@/types'

// ── Callback types ───────────────────────────────────────────────────────────
type MessageHandler = (msg: Message) => void
type ChunkHandler   = (chunk: string) => void
type DoneHandler    = (msg: Message) => void
type ErrorHandler   = (message: string) => void

// ── Module-level singletons ──────────────────────────────────────────────────
let socket: Socket | null = null

const connected        = ref(false)
const streaming        = ref(false)
const streamingContent = ref('')
const statusMessage    = ref('')

// Callbacks stored at module level so they survive component re-mounts
const _callbacks = {
  onMessageSaved: null as MessageHandler | null,
  onChunk:        null as ChunkHandler   | null,
  onDone:        null as DoneHandler    | null,
  onError:       null as ErrorHandler   | null,
}

// ── Socket factory ────────────────────────────────────────────────────────────
function getOrCreateSocket(): Socket {
  if (socket) return socket

  const SOCKET_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

  socket = io(SOCKET_URL, {
    path: '/ws/socket.io',
    withCredentials: true,   // send the httpOnly access_token cookie
    autoConnect: true,
    reconnection: true,
    reconnectionDelay: 1500,
    reconnectionAttempts: 10,
    transports: ['websocket', 'polling'],
  })

  // ── Lifecycle ──────────────────────────────────────────────────────────────
  socket.on('connect', () => {
    connected.value = true
    console.info('[socket] connected:', socket!.id)
  })

  socket.on('disconnect', (reason) => {
    connected.value = false
    streaming.value = false
    statusMessage.value = ''
    console.info('[socket] disconnected:', reason)
  })

  socket.on('connect_error', (err) => {
    console.error('[socket] connection error:', err.message)
  })

  // ── Chat events ────────────────────────────────────────────────────────────
  socket.on('message_saved', (msg: Message) => {
    _callbacks.onMessageSaved?.(msg)
  })

  socket.on('message_status', (data: { label?: string }) => {
    if (data?.label) {
      statusMessage.value = data.label
    }
  })

  socket.on('message_chunk', (data: { chunk: string }) => {
    streaming.value = true
    statusMessage.value = ''
    streamingContent.value += data.chunk
    _callbacks.onChunk?.(data.chunk)
  })

  socket.on('message_done', (msg: Message) => {
    streaming.value = false
    streamingContent.value = ''
    statusMessage.value = ''
    _callbacks.onDone?.(msg)
  })

  socket.on('message_error', (data: { message: string }) => {
    streaming.value = false
    streamingContent.value = ''
    statusMessage.value = ''
    _callbacks.onError?.(data.message)
  })

  return socket
}

// ── Public composable ────────────────────────────────────────────────────────
export function useSocketChat() {
  const sock = getOrCreateSocket()

  /**
   * Send a user message over the socket.
   * Resets streaming state immediately so the UI shows a typing indicator.
   */
  function sendMessage(
    sessionId: string,
    content: string,
    options?: { provider?: string; model?: string; docIds?: string[] }
  ): void {
    streaming.value = true
    streamingContent.value = ''
    statusMessage.value = 'Thinking…'
    sock.emit('send_message', {
      session_id: sessionId,
      message: content,
      ...(options?.provider ? { provider: options.provider } : {}),
      ...(options?.model ? { model: options.model } : {}),
      ...(options?.docIds?.length ? { doc_ids: options.docIds } : {}),
    })
  }

  // Callback registration — last caller wins (fine for singleton view usage)
  function onMessageSaved(cb: MessageHandler) { _callbacks.onMessageSaved = cb }
  function onChunk(cb: ChunkHandler)          { _callbacks.onChunk        = cb }
  function onDone(cb: DoneHandler)            { _callbacks.onDone         = cb }
  function onError(cb: ErrorHandler)          { _callbacks.onError        = cb }

  return {
    connected:        readonly(connected),
    streaming:        readonly(streaming),
    streamingContent: readonly(streamingContent),
    statusMessage:    readonly(statusMessage),
    sendMessage,
    onMessageSaved,
    onChunk,
    onDone,
    onError,
  }
}
