<script setup lang="ts">
import { ref, onMounted, nextTick, watch, computed } from "vue"
import { useRoute } from 'vue-router'
import { MdPreview } from "md-editor-v3"
import "md-editor-v3/lib/style.css"
import { sendMessage, type Chat } from "../../../apis/chat"
import { useHistoryChatStore } from "../../../store/history_chat_msg"
import { useUserStore } from "../../../store/user"
import { ElScrollbar, ElInput, ElButton, ElMessage, ElUpload, ElIcon } from "element-plus"
import { UploadFilled, Promotion, Loading, VideoPause, Check, Close } from '@element-plus/icons-vue'

// Import static assets
import defaultUserAvatar from '../../../assets/user.svg';
import defaultRobotAvatar from '../../../assets/robot.svg';

// 浣跨敤涓嶤hatMessage鎺ュ彛涓畾涔夌殑eventInfo绫诲瀷涓€鑷寸殑鎺ュ彛
interface EventInfo {
  event_type: string
  show: boolean
  status: string
  message: string
  source_type?: string
}

interface EventStatus {
  id: string
  event_type: string
  message: string
  status: 'START' | 'END' | 'ERROR'
  timestamp: number
  loading: boolean
  success: boolean
  error: boolean
}

const searchInput = ref("")
const sendQuestion = ref(true)
const historyChatStore = useHistoryChatStore()
const userStore = useUserStore()
const scrollbar = ref<InstanceType<typeof ElScrollbar>>()
const route = useRoute()
const abortCtrl = ref<AbortController | null>(null)
const isCancelled = ref(false)
// 鏍囪鏄惁鏈夋鍦ㄨ繘琛岀殑浜嬩欢
const hasActiveEvents = ref(false)
// 淇濆瓨涓婁紶鏂囦欢鐨刄RL鍜屾枃浠跺悕
const fileUrl = ref("")
const fileName = ref("")

// 涓婁紶璇锋眰澶?
const uploadHeaders = computed(() => ({
  'Authorization': `Bearer ${localStorage.getItem('token') || ''}`
}))

// 浜嬩欢鐘舵€佺鐞?
const eventStatusMap = ref<Map<string, EventStatus>>(new Map())
const eventDisplayOrder = ref<string[]>([])

// Get user avatar from store or use default
const userAvatar = computed(() => userStore.userInfo?.avatar || defaultUserAvatar)
// Get AI avatar from store or use default
const aiAvatar = computed(() => historyChatStore.logo || defaultRobotAvatar)

// 璁＄畻鏄剧ず鐨勪簨浠跺垪琛?
const displayEventList = computed(() => {
  return eventDisplayOrder.value.map(id => eventStatusMap.value.get(id)).filter(Boolean) as EventStatus[]
})

// 妫€鏌ユ槸鍚︽湁娲昏穬浜嬩欢
const checkActiveEvents = (chatItem: any) => {
  if (!chatItem.eventInfo || chatItem.eventInfo.length === 0) {
    return false
  }
  return chatItem.eventInfo.some((event: EventInfo) => event.status === 'START')
}

const handleUploadSuccess = (response: any, file: any, fileList: any) => {
  ElMessage.success(`鏂囦欢 ${file.name} 涓婁紶鎴愬姛!`)
  console.log(response)
  // 淇濆瓨涓婁紶鎴愬姛杩斿洖鐨勬枃浠禪RL鍜屾枃浠跺悕
  if (response && response.data) {
    fileUrl.value = response.data
    fileName.value = file.name
  }
}

const handleUploadError = (error: any, file: any, fileList: any) => {
  ElMessage.error(`鏂囦欢 ${file.name} 涓婁紶澶辫触.`)
  console.error(error)
}

// 鍙栨秷涓婁紶鐨勬枃浠?
const cancelUploadedFile = () => {
  fileUrl.value = ""
  fileName.value = ""
  ElMessage.info('宸插彇娑堥€夋嫨鐨勬枃浠?)
}

// 鍒ゆ柇鏄惁涓哄浘鐗囨枃浠朵互渚垮睍绀虹缉鐣ュ浘
const isImageFile = (name: string) => {
  return /\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(name)
}


// Function to scroll to the bottom of the chat
function scrollBottom() {
  nextTick(() => {
    scrollbar.value?.wrapRef?.scrollTo(0, scrollbar.value?.wrapRef.scrollHeight)
  })
}

// 娓呯┖浜嬩欢鐘舵€?
const clearEventStatus = () => {
  eventStatusMap.value.clear()
  eventDisplayOrder.value = []
}

// 澶勭悊浜嬩欢鐘舵€佹洿鏂?
const handleEventStatus = (parsedData: any) => {
  const { data } = parsedData
  
  // 纭繚浜嬩欢鏈塼itle瀛楁锛屽鏋滄病鏈夊垯浣跨敤event_type鎴栭粯璁ゅ€?
  const eventId = data.title || data.event_type || "event"
  const { status, message, source_type } = data
  
  // 鑾峰彇鏈€鍚庝竴鏉I娑堟伅
  const lastChat = historyChatStore.chatArr[historyChatStore.chatArr.length - 1]
  
  // 鍒濆鍖杄ventInfo鏁扮粍锛堝鏋滀笉瀛樺湪锛?
  if (!lastChat.eventInfo) {
    lastChat.eventInfo = []
  }
  
  // 鏌ユ壘鏄惁宸叉湁鐩稿悓浜嬩欢绫诲瀷鐨勪簨浠?
  const existingEventIndex = lastChat.eventInfo.findIndex(
    (event) => event.event_type === eventId
  )
  
  if (status === 'START') {
    // 濡傛灉鏄柊浜嬩欢锛屾坊鍔犲埌浜嬩欢鍒楄〃
    if (existingEventIndex === -1) {
      lastChat.eventInfo.push({
        event_type: eventId,
        message: message || "澶勭悊涓?..",
        status: status,
        show: false, // 榛樿鎶樺彔
        source_type: source_type || ''
      })
    } else {
      // 鏇存柊宸叉湁浜嬩欢
      lastChat.eventInfo[existingEventIndex].status = status
      lastChat.eventInfo[existingEventIndex].message = message || "澶勭悊涓?.."
      if (source_type) {
        lastChat.eventInfo[existingEventIndex].source_type = source_type
      }
    }
    // 璁剧疆鏈夋椿璺冧簨浠?
    hasActiveEvents.value = true
  } else if (status === 'END' || status === 'ERROR') {
    // 鏇存柊宸叉湁浜嬩欢鐘舵€?
    if (existingEventIndex !== -1) {
      lastChat.eventInfo[existingEventIndex].status = status
      if (message) {
        lastChat.eventInfo[existingEventIndex].message = message
      }
      if (source_type) {
        lastChat.eventInfo[existingEventIndex].source_type = source_type
      }
    } else {
      // 濡傛灉娌℃湁鎵惧埌瀵瑰簲鐨勪簨浠讹紝鍒涘缓涓€涓柊浜嬩欢
      lastChat.eventInfo.push({
        event_type: eventId,
        message: message || (status === 'END' ? "宸插畬鎴? : "澶勭悊鍑洪敊"),
        status: status,
        show: false, // 榛樿鎶樺彔
        source_type: source_type || ''
      })
    }
    
    // 妫€鏌ユ槸鍚﹁繕鏈夊叾浠栨椿璺冧簨浠?
    hasActiveEvents.value = checkActiveEvents(lastChat)
  }
  
  scrollBottom()
}

// Function to handle sending a message
const personQuestion = async () => {
  if (!historyChatStore.dialogId) {
    ElMessage.error('鏈幏鍙栧埌浼氳瘽 ID锛岃鍏堥€夋嫨鎴栧垱寤轰細璇?)
    return
  }
  if (searchInput.value.trim() && sendQuestion.value) {
    sendQuestion.value = false
    isCancelled.value = false
    hasActiveEvents.value = false
    const currentInput = searchInput.value
    searchInput.value = ""

    historyChatStore.chatArr.push({
      personMessage: { content: currentInput },
      aiMessage: { content: "" }, // 璁剧疆鍒濆绌哄唴瀹癸紝鍚庣画浼氳chunks绱姞
      eventInfo: [] // 鍒濆鍖栦簨浠朵俊鎭暟缁?
    })
    scrollBottom()

    const data: Chat = {
      dialogId: historyChatStore.dialogId,
      userInput: currentInput,
    }
    
    // 濡傛灉鏈変笂浼犵殑鏂囦欢URL锛屾坊鍔犲埌璇锋眰涓?
    if (fileUrl.value) {
      data.fileUrl = fileUrl.value
    }

    try {
      abortCtrl.value = sendMessage(
        data,
        (msg: any) => {
          if (isCancelled.value) {
            historyChatStore.chatArr[historyChatStore.chatArr.length - 1].aiMessage.content = '宸插彇娑堟湰娆″璇濓紒'
            return
          }
          try {
            const parsedData = JSON.parse(msg.data)
            // 绉婚櫎杩欎簺鍙兘鍚湁鏁忔劅淇℃伅鐨勬棩蹇?
            // console.log("---------------------------")
            // console.log(parsedData.data)
            
            if (parsedData.data.tools && Array.isArray(parsedData.data.tools)) {
              // data.value.tools = parsedData.data.tools // This line was removed from the original file
            }
            // 鍙湁褰撲笉鏄痳esponse_chunk绫诲瀷鏃讹紝鎵嶈缃暣涓猚ontent
            if (parsedData.type !== 'response_chunk') {
              historyChatStore.chatArr[historyChatStore.chatArr.length - 1].aiMessage.content = parsedData.data.content || ''
            }
            if (parsedData.data.session_id) {
              // sessionId.value = parsedData.data.session_id // This line was removed from the original file
              // sessionStore().updateSessionId(sessionId.value) // This line was removed from the original file
            }
            // 澶勭悊涓嶅悓绫诲瀷鐨勬秷鎭?
            if (parsedData.type === 'response_chunk') {
              // 绱姞chunk鍐呭鑰屼笉鏄浛鎹?
              const lastMessage = historyChatStore.chatArr[historyChatStore.chatArr.length - 1]
              if (!lastMessage.aiMessage.content) {
                lastMessage.aiMessage.content = parsedData.data.chunk
              } else {
                lastMessage.aiMessage.content += parsedData.data.chunk
              }
              scrollBottom()
              // console.log('銆怌hunk鎺ユ敹銆戝綋鍓嶇疮鍔犲唴瀹?', lastMessage.aiMessage.content) // 璋冭瘯鐢?
            } else if (parsedData.type === 'event') {
              // 澶勭悊浜嬩欢娑堟伅
              handleEventStatus(parsedData)
            } else if (parsedData.type === 'knowledge') {
              historyChatStore.chatArr.push({
                personMessage: { content: '' },
                aiMessage: { content: '[鐭ヨ瘑搴撴绱㈢粨鏋淽\n' + (parsedData.data.message || ''), type: 'knowledge' },
                eventInfo: []
              })
              scrollBottom()
            } else if (parsedData.type === 'error') {
              historyChatStore.chatArr.push({
                personMessage: { content: '' },
                aiMessage: { content: '[閿欒]\n' + (parsedData.data.message || ''), type: 'error' },
                eventInfo: []
              })
              scrollBottom()
            } else if (parsedData.type === 'heartbeat') {
              // 蹇冭烦鍖呭彲蹇界暐
            } else {
              // 鍏朵粬绫诲瀷浣滀负鏅€氭秷鎭睍绀?
              historyChatStore.chatArr.push({
                personMessage: { content: '' },
                aiMessage: { content: '[绯荤粺娑堟伅]\n' + JSON.stringify(parsedData.data), type: 'system' },
                eventInfo: []
              })
              scrollBottom()
            }
          } catch (error) {
            console.error('瑙ｆ瀽娑堟伅澶辫触:', error)
          }
        },
        () => {
          sendQuestion.value = true
          abortCtrl.value = null
          hasActiveEvents.value = false
          // 娓呯┖鏂囦欢URL鍜屾枃浠跺悕
          fileUrl.value = ""
          fileName.value = ""
        }
      )
    } catch (error) {
      ElMessage.error('鍙戦€佹秷鎭け璐ワ紝璇烽噸璇?)
      sendQuestion.value = true
      abortCtrl.value = null
      hasActiveEvents.value = false
      // 娓呯┖鏂囦欢URL鍜屾枃浠跺悕
      fileUrl.value = ""
      fileName.value = ""
    }
  }
}

const stopGeneration = () => {
  if (abortCtrl.value) {
    // console.log('[stopGeneration] 鐢ㄦ埛鐐瑰嚮鏆傚仠, abort 璇锋眰')
    isCancelled.value = true
    abortCtrl.value.abort()
    const lastMessage = historyChatStore.chatArr[historyChatStore.chatArr.length - 1]
    if (lastMessage) {
      //lastMessage.aiMessage.content = '宸插彇娑堟湰娆I鐢熸垚锛?
      sendQuestion.value = true
      abortCtrl.value = null
      hasActiveEvents.value = false
      ElMessage.info('宸插彇娑堟湰娆I鐢熸垚锛?)
    }
  }
}

// 鍒囨崲浜嬩欢淇℃伅鐨勫睍寮€/鎶樺彔鐘舵€?
const toggleEventInfo = (event: EventInfo) => {
  event.show = !event.show
}

// Load history on mount
onMounted(() => {
  const dialog_id = route.query.dialog_id
  const message = route.query.message
  
  if (dialog_id) {
    historyChatStore.dialogId = dialog_id as string
    historyChatStore.HistoryChat(dialog_id as string).then(() => {
        scrollBottom()
        
        // 濡傛灉鏈夋潵鑷椤电殑鎼滅储娑堟伅锛岃嚜鍔ㄥ彂閫?
        if (message && typeof message === 'string') {
          searchInput.value = message
          nextTick(() => {
            personQuestion()
          })
        }
    })
  } else if (message && typeof message === 'string') {
    // 鏂颁細璇濓紝鐩存帴鍙戦€侀椤电殑鎼滅储娑堟伅
    searchInput.value = message
    nextTick(() => {
      personQuestion()
    })
  }
})

// Watch for route changes to load new chat history
watch(
  () => route.query.dialog_id,
  (newVal, oldVal) => {
    if (newVal && newVal !== oldVal) {
      historyChatStore.dialogId = newVal as string
      historyChatStore.HistoryChat(newVal as string).then(() => {
        scrollBottom()
        
        // 濡傛灉鏈夋潵鑷椤电殑鎼滅储娑堟伅锛岃嚜鍔ㄥ彂閫?
        const message = route.query.message
        if (message && typeof message === 'string') {
          searchInput.value = message
          nextTick(() => {
            personQuestion()
          })
        }
      })
    }
  }
)

// Watch for new messages to scroll down
watch(
  () => historyChatStore.chatArr,
  (newVal) => {
    // console.log('銆愭秷鎭洿鏂般€戝巻鍙叉秷鎭暟缁勬洿鏂?', JSON.stringify(newVal))
    scrollBottom()
  },
  { deep: true }
)
</script>

<template>
  <div class="chat-container">
    <div class="chat-conversation">
      <el-scrollbar ref="scrollbar">
        <!-- 鑱婂ぉ娑堟伅鍖?-->
        <div v-for="(item, index) in historyChatStore.chatArr" :key="index" class="message-group">
          <!-- User Message -->
          <div v-if="item.personMessage.content" class="user-message">
            <div class="message-content">
              <span>{{ item.personMessage.content }}</span>
            </div>
            <img :src="userAvatar" alt="User Avatar" class="avatar" />
          </div>
          
          <!-- AI Message -->
          <div v-if="item.aiMessage.content || (!sendQuestion && index === historyChatStore.chatArr.length - 1)" class="ai-message" :class="item.aiMessage.type ? 'ai-message-' + item.aiMessage.type : ''">
            <img :src="aiAvatar" alt="AI Avatar" class="avatar" />
            <div class="message-content">
              <!-- 浜嬩欢杩涘害淇℃伅锛屾瘡涓簨浠朵竴琛岋紝鍙姌鍙?-->
              <div v-if="item.eventInfo && item.eventInfo.length" class="event-info-list">
                <div v-for="(event, evIdx) in item.eventInfo" :key="evIdx" class="event-info-row" :class="event.status">
                  <div class="event-info-header" @click="toggleEventInfo(event)">
                    <el-icon v-if="event.status === 'START'" class="rotating"><Loading /></el-icon>
                    <el-icon v-else-if="event.status === 'END'" class="success-icon"><Check /></el-icon>
                    <el-icon v-else-if="event.status === 'ERROR'" class="error-icon"><Close /></el-icon>
                    <span
                      v-if="event.source_type"
                      class="source-type-tag"
                      :class="'source-' + String(event.source_type).toLowerCase()"
                    >{{ event.source_type }}</span>
                    <span class="event-info-title">{{ event.event_type }}</span>
                    <span class="event-info-status">
                      {{ event.status === 'START' ? '杩涜涓? : event.status === 'END' ? '宸插畬鎴? : '澶辫触' }}
                    </span>
                    <span class="event-info-toggle">{{ event.show ? '鏀惰捣' : '灞曞紑' }}</span>
                  </div>
                  <div v-if="event.show" class="event-info-message">
                    {{ event.message }}
                  </div>
                </div>
              </div>
              
              <!-- Loading Indicator - 鍙湪娌℃湁娲昏穬浜嬩欢鏃舵樉绀?-->
              <div v-if="!item.aiMessage.content && !sendQuestion && index === historyChatStore.chatArr.length - 1 && !hasActiveEvents" class="loading-spinner">
                  <el-icon class="is-loading" :size="20"><Loading /></el-icon>
              </div>
              <template v-else>
                <div v-if="item.aiMessage.type === 'knowledge'" style="color: #ff9f43;">
                  <MdPreview :editorId="'ai-knowledge-' + index" :modelValue="item.aiMessage.content" />
                </div>
                <div v-else-if="item.aiMessage.type === 'event'" style="color: #67c23a;">
                  <MdPreview :editorId="'ai-event-' + index" :modelValue="item.aiMessage.content" />
                </div>
                <div v-else-if="item.aiMessage.type === 'error'" style="color: #f56c6c;">
                  <MdPreview :editorId="'ai-error-' + index" :modelValue="item.aiMessage.content" />
                </div>
                <div v-else-if="item.aiMessage.type === 'system'" style="color: #e6a23c;">
                  <MdPreview :editorId="'ai-system-' + index" :modelValue="item.aiMessage.content" />
                </div>
                <MdPreview v-else :editorId="'ai-' + index" :modelValue="item.aiMessage.content" />
              </template>
            </div>
          </div>
        </div>
      </el-scrollbar>
    </div>

    <div class="input-area">
      <el-upload
        action="/api/v1/upload"
        :headers="uploadHeaders"
        :on-success="handleUploadSuccess"
        :on-error="handleUploadError"
        :show-file-list="false"
        :disabled="!!fileUrl"
      >
        <el-button circle class="action-btn" :class="{ 'file-uploaded': fileUrl }">
          <el-icon><UploadFilled /></el-icon>
        </el-button>
      </el-upload>
      <div class="input-wrapper">
        <!-- 宸蹭笂浼犳枃浠舵樉绀?-->
        <div v-if="fileUrl" class="uploaded-file-tag">
          <span class="file-avatar" aria-hidden="true">
            <img v-if="isImageFile(fileName)" :src="fileUrl" alt="" />
            <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M21.44 11.05l-7.07 7.07a5 5 0 01-7.07-7.07l7.07-7.07a3 3 0 114.24 4.24l-7.07 7.07a1 1 0 01-1.41-1.41l6.36-6.36" stroke="#ff9f43" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </span>
          <a class="file-name" :href="fileUrl" target="_blank" rel="noopener" :title="fileName">{{ fileName }}</a>
          <el-button size="small" type="danger" text @click="cancelUploadedFile" class="cancel-btn" title="绉婚櫎">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
        <el-input
          v-model="searchInput"
          type="textarea"
          :autosize="{ minRows: 1, maxRows: 4 }"
          placeholder="璇疯緭鍏ユ偍鐨勯棶棰?.."
          @keydown.enter.exact.prevent="personQuestion"
          class="message-input"
        />
      </div>
      <el-button
        @click="sendQuestion ? personQuestion() : stopGeneration()"
        type="primary"
        circle
        class="send-btn"
        :class="{ 'pause-mode': !sendQuestion }"
        :disabled="sendQuestion ? !searchInput.trim() : false"
      >
        <el-icon v-if="sendQuestion"><Promotion /></el-icon>
        <el-icon v-else><VideoPause /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: #f7f8fa;
}

.chat-conversation {
  flex: 1;
  padding: 20px;
  overflow-y: hidden;
  
  .message-group {
    margin-bottom: 20px;
  }

  .ai-message {
    display: flex;
    align-items: flex-start;
    justify-content: flex-start;

    .avatar {
      width: 40px;
      height: 40px;
      border-radius: 50%;
      margin-right: 15px;
      flex-shrink: 0;
      border: 1px solid #eee;
    }

    .message-content {
      background-color: #ffffff;
      border-radius: 18px;
      padding: 12px 18px;
      max-width: 70%;
      color: #333;
      box-shadow: 0 2px 8px rgba(0,0,0,0.05);
      word-break: break-word;
    }
  }

  .user-message {
    display: flex;
    justify-content: flex-end;
    align-items: flex-start;

    .avatar {
      width: 40px;
      height: 40px;
      border-radius: 50%;
      margin-left: 12px;
      flex-shrink: 0;
      border: 1px solid #ffe0b2;
    }

    .message-content {
      display: flex;
      align-items: center;
      background: linear-gradient(135deg, #ff9f43, #ff8c1a);
      color: white;
      border-radius: 18px;
      padding: 12px 18px;
      max-width: 70%;
      box-shadow: 0 4px 12px rgba(255, 159, 67, 0.2);
    }
  }
}

/* 浜嬩欢杩涘害淇℃伅鏍峰紡 */
.event-info-list {
  margin-bottom: 12px;
}

.event-info-row {
  margin-bottom: 8px;
  border-radius: 8px;
  padding: 8px 12px;
  background: #fffbf7;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  flex-direction: column;
  border: 1px solid #ffe0b2;
  
  &.START { 
    border-left: 4px solid #ff9f43; 
    background: #fff3e0;
  }
  
  &.END { 
    border-left: 4px solid #67c23a; 
    background: #f0fff4;
  }
  
  &.ERROR { 
    border-left: 4px solid #ff6b6b; 
    background: #fff0f0;
  }
  
  &:hover {
    transform: translateX(2px);
    border-color: #ff9f43;
  }
}

.event-info-header { 
  display: flex; 
  align-items: center; 
}

.event-info-title { 
  margin-left: 8px; 
  font-weight: 600;
  color: #5c3d2e;
}

.event-info-status {
  margin-left: 8px;
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 10px;
  background: #fff3e0;
  
  .START & {
    background: #ffe3c3;
    color: #ff9f43;
  }
  
  .END & {
    background: #e7f9eb;
    color: #67c23a;
  }
  
  .ERROR & {
    background: #ffeded;
    color: #ff6b6b;
  }
}

.event-info-toggle { 
  margin-left: auto; 
  color: #ffbd69; 
  font-size: 12px;
  
  &:hover {
    color: #ff9f43;
  }
}

.event-info-message { 
  margin-top: 8px; 
  color: #5c3d2e;
  padding: 8px;
  background: rgba(255, 255, 255, 0.7);
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.5;
}

.rotating { 
  animation: spin 1.2s linear infinite;
  color: #ff9f43;
}

.success-icon {
  color: #67c23a;
}

.error-icon {
  color: #ff6b6b;
}

@keyframes spin { 
  from { transform: rotate(0deg); } 
  to { transform: rotate(360deg); } 
}

.loading-spinner {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 28px;
  color: #ff9f43;
}

.input-area {
  display: flex;
  align-items: flex-end;
  padding: 15px 20px;
  border-top: 1px solid #ffe0b2;
  background-color: #ffffff;
  box-shadow: 0 -4px 12px rgba(255, 159, 67, 0.05);

  .action-btn {
    margin-right: 10px;
    background-color: #fffbf7;
    border: 1px solid #ffe0b2;
    width: 48px;
    height: 48px;
    font-size: 24px;
    color: #ffbd69;
    transition: all 0.3s ease;
    &:hover {
      background-color: #fff3e0;
      color: #ff9f43;
      border-color: #ff9f43;
    }
    &.file-uploaded {
      background-color: #67c23a;
      color: white;
      &:hover {
        background-color: #5daf34;
      }
    }
    &:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
  }

  .input-wrapper {
    flex-grow: 1;
    position: relative;
  }

  .uploaded-file-tag {
    position: absolute;
    top: -32px;
    left: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    background: #fff3e0;
    border: 1px solid #ffbd69;
    border-radius: 16px;
    font-size: 12px;
    z-index: 10;
    box-shadow: 0 4px 8px rgba(255, 159, 67, 0.1);

    .file-avatar {
      width: 22px;
      height: 22px;
      border-radius: 6px;
      overflow: hidden;
      background: white;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      border: 1px solid #ffe0b2;
      img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }
      svg {
        stroke: #ff9f43;
      }
    }

    .file-name {
      color: #ff9f43;
      text-decoration: none;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      max-width: 180px;
      font-weight: 600;
    }

    .cancel-btn {
      padding: 0;
      width: 20px;
      height: 20px;
      min-height: 20px;
      font-size: 12px;
      margin-left: 4px;
      color: #ff6b6b;
      
      &:hover {
        background-color: #fff0f0;
      }
      :deep(.el-icon) {
        font-size: 16px;
      }
    }
  }

  .message-input {
    width: 100%;
    :deep(.el-textarea__inner) {
      border-radius: 20px;
      background-color: #fffbf7;
      box-shadow: none;
      border: 1px solid #ffe0b2;
      padding: 12px 18px;
      color: #5c3d2e;
      &::placeholder {
        color: #ffbd69;
      }
      &:focus {
        border-color: #ff9f43;
        background-color: #ffffff;
        box-shadow: 0 0 0 3px rgba(255, 159, 67, 0.1);
      }
    }
  }

  .send-btn {
    margin-left: 10px;
    background: linear-gradient(135deg, #ff9f43, #ff8c1a);
    border: none;
    width: 48px;
    height: 48px;
    font-size: 24px;
    box-shadow: 0 4px 12px rgba(255, 159, 67, 0.3);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    &:hover:not(:disabled) {
      transform: translateY(-2px);
      box-shadow: 0 6px 16px rgba(255, 159, 67, 0.4);
    }
    &:active:not(:disabled) {
      transform: translateY(0);
    }
    &:disabled {
      background: #ffbd69;
      opacity: 0.6;
      box-shadow: none;
    }
    &.pause-mode {
      background: #ff6b6b;
      box-shadow: 0 4px 12px rgba(255, 107, 107, 0.3);
      &:hover {
        background: #ff5252;
      }
    }
  }
}


// Override MdPreview background
:deep(.md-editor-preview-wrapper) {
    background-color: transparent !important;
}

:deep(.el-scrollbar__view) {
  padding: 10px;
}

.source-type-tag {
  display: inline-flex;
  align-items: center;
  padding: 1px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  line-height: 1.4;
  margin-right: 6px;
  color: #fff;
}
.source-type-tag.source-tool { background: #409eff; }
.source-type-tag.source-mcp { background: #67c23a; }
.source-type-tag.source-skill { background: #e6a23c; }

</style>