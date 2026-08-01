/**
 * Link Collector / Video AI Studio
 * 文件：Config.gs
 *
 * 保留原 APK 的 verify/save 接口，新增：
 * ping / get_jobs / update_job
 */
const FB_COLLECTOR_CONFIG = (() => {
  const PROJECT_NAME = 'Link Collector';
  const API_VERSION = '1.1.0';
  const TIME_ZONE = 'Europe/Vienna';

  const DATE_FORMAT = 'yyyy-MM-dd';
  const TIME_FORMAT = 'HH:mm:ss';
  const DATETIME_FORMAT = 'yyyy-MM-dd HH:mm:ss';

  const HTTP_METHOD_POST = 'POST';
  const CONTENT_TYPE_JSON = 'application/json';
  const CHARACTER_SET_UTF8 = 'UTF-8';

  const PARAM_ACTION = 'action';
  const PARAM_INVITE_CODE = 'inviteCode';
  const PARAM_URL = 'url';
  const PARAM_NOTE = 'note';
  const PARAM_ID = 'id';
  const PARAM_STATUS = 'status';
  const PARAM_LIMIT = 'limit';
  const PARAM_TRANSCRIPT = 'transcript';
  const PARAM_LANGUAGE = 'language';
  const PARAM_ERROR_MESSAGE = 'errorMessage';

  const ACTION_VERIFY = 'verify';
  const ACTION_SAVE = 'save';
  const ACTION_PING = 'ping';
  const ACTION_COUNT_JOBS = 'count_jobs';
  const ACTION_GET_JOBS = 'get_jobs';
  const ACTION_UPDATE_JOB = 'update_job';

  const SHEET_USERS = 'Users';
  const SHEET_VIDEOS = 'Videos';
  const SHEET_CONFIG = 'Config';
  const SHEET_LOG = 'Log';

  const USERS_HEADER_INVITE_CODE = 'InviteCode';
  const USERS_HEADER_NAME = 'Name';
  const USERS_HEADER_ENABLED = 'Enabled';

  const VIDEOS_HEADER_DATE = 'Date';
  const VIDEOS_HEADER_TIME = 'Time';
  const VIDEOS_HEADER_USER = 'User';
  const VIDEOS_HEADER_INVITE_CODE = 'InviteCode';
  const VIDEOS_HEADER_URL = 'URL';
  const VIDEOS_HEADER_REFERENCE_NOTE = 'Reference Note';
  const VIDEOS_HEADER_VIDEO_ID = 'VideoID';
  const VIDEOS_HEADER_DUPLICATE = 'Duplicate';
  const VIDEOS_HEADER_STATUS = 'Status';

  // Video AI Studio 使用的列。
  const VIDEOS_HEADER_TRANS_STATUS = 'Trans_Status';
  const VIDEOS_HEADER_TRANSCRIPT = '转译';
  const VIDEOS_HEADER_TRANSLATION_CHINESE = '翻译Chinese';
  const VIDEOS_HEADER_LANGUAGE = 'Language';
  const VIDEOS_HEADER_ERROR_MESSAGE = 'ErrorMessage';
  const VIDEOS_HEADER_UPDATED_TIME = 'Trans_UpdatedTime';

  const CONFIG_HEADER_KEY = 'Key';
  const CONFIG_HEADER_VALUE = 'Value';

  const CONFIG_KEY_VERSION = 'Version';
  const CONFIG_KEY_DAILY_GOAL = 'DailyGoal';
  const CONFIG_KEY_TREE_LEVEL_1 = 'TreeLevel1';
  const CONFIG_KEY_TREE_LEVEL_2 = 'TreeLevel2';
  const CONFIG_KEY_TREE_LEVEL_3 = 'TreeLevel3';

  const DEFAULT_VERSION = 1;
  const DEFAULT_DAILY_GOAL = 100;
  const DEFAULT_TREE_LEVEL_1 = 20;
  const DEFAULT_TREE_LEVEL_2 = 50;
  const DEFAULT_TREE_LEVEL_3 = 100;

  const VIDEO_STATUS_SAVED = 'SAVED';
  const VIDEO_STATUS_DUPLICATE = 'DUPLICATE';
  const VIDEO_STATUS_INVALID_URL = 'INVALID_URL';
  const VIDEO_STATUS_FAILED = 'FAILED';

  const TRANS_STATUS_WAITING = 'Waiting';
  const TRANS_STATUS_DOWNLOADING = 'Downloading';
  const TRANS_STATUS_EXTRACTING = 'Extracting';
  const TRANS_STATUS_TRANSCRIBING = 'Transcribing';
  const TRANS_STATUS_COMPLETED = 'Completed';
  const TRANS_STATUS_FAILED = 'Failed';

  const LOG_HEADER_TIME = 'Time';
  const LOG_HEADER_INVITE_CODE = 'InviteCode';
  const LOG_HEADER_ACTION = 'Action';
  const LOG_HEADER_RESULT = 'Result';
  const LOG_HEADER_MESSAGE = 'Message';

  const LOG_RESULT_SUCCESS = 'SUCCESS';
  const LOG_RESULT_FAILED = 'FAILED';

  const BOOLEAN_TRUE = true;
  const BOOLEAN_FALSE = false;
  const ENABLED_VALUE_TRUE = 'TRUE';
  const ENABLED_VALUE_ONE = '1';
  const ENABLED_VALUE_YES = 'YES';
  const ENABLED_VALUE_ENABLED = 'ENABLED';

  const EMPTY_STRING = '';

  const MESSAGE_SUCCESS = 'Success';
  const MESSAGE_INVITE_VERIFIED = 'Invite code verified';
  const MESSAGE_VIDEO_SAVED = 'Video saved successfully';
  const MESSAGE_VIDEO_DUPLICATE = 'Video already exists';
  const MESSAGE_INVALID_JSON = 'Invalid JSON request body';
  const MESSAGE_ACTION_REQUIRED = 'Action is required';
  const MESSAGE_ACTION_INVALID = 'Action invalid';
  const MESSAGE_INVITE_CODE_REQUIRED = 'Invite code is required';
  const MESSAGE_INVITE_CODE_INVALID = 'Invite code invalid';
  const MESSAGE_USER_DISABLED = 'User disabled';
  const MESSAGE_URL_REQUIRED = 'URL is required';
  const MESSAGE_URL_INVALID = 'Facebook video URL invalid';
  const MESSAGE_VIDEO_ID_NOT_FOUND = 'Unable to extract video ID';
  const MESSAGE_INTERNAL_ERROR = 'Internal server error';
  const MESSAGE_SHEET_NOT_FOUND = 'Required sheet not found';
  const MESSAGE_HEADER_NOT_FOUND = 'Required sheet header not found';
  const MESSAGE_CONFIG_NOT_FOUND = 'Required configuration not found';

  const FACEBOOK_DOMAIN_MAIN = 'facebook.com';
  const FACEBOOK_DOMAIN_WWW = 'www.facebook.com';
  const FACEBOOK_DOMAIN_MOBILE = 'm.facebook.com';
  const FACEBOOK_DOMAIN_TOUCH = 'touch.facebook.com';
  const FACEBOOK_DOMAIN_FB_WATCH = 'fb.watch';
  const FACEBOOK_DOMAIN_WWW_FB_WATCH = 'www.fb.watch';

  const FACEBOOK_PATH_SHARE_VIDEO = '/share/v/';
  const FACEBOOK_PATH_REEL = '/reel/';
  const FACEBOOK_PATH_WATCH = '/watch/';
  const FACEBOOK_PATH_VIDEO_PHP = '/video.php';
  const FACEBOOK_VIDEO_QUERY_KEY = 'v';

  const HEADER_ROW_NUMBER = 1;
  const FIRST_DATA_ROW_NUMBER = 2;
  const MINIMUM_DATA_COLUMN = 1;
  const SCRIPT_LOCK_TIMEOUT_MS = 30000;

  const CACHE_KEY_CONFIG = 'FB_COLLECTOR_CONFIG_CACHE';
  const CACHE_KEY_USERS = 'FB_COLLECTOR_USERS_CACHE';
  const CACHE_EXPIRATION_SECONDS = 300;

  const INVITE_CODE_MIN_LENGTH = 1;
  const INVITE_CODE_MAX_LENGTH = 100;
  const URL_MAX_LENGTH = 2048;

  const USERS_HEADERS = Object.freeze([
    USERS_HEADER_INVITE_CODE,
    USERS_HEADER_NAME,
    USERS_HEADER_ENABLED
  ]);

  // 这里只保留 APK 原来必须的表头，避免影响现有 Videos 表。
  const VIDEOS_HEADERS = Object.freeze([
    VIDEOS_HEADER_DATE,
    VIDEOS_HEADER_TIME,
    VIDEOS_HEADER_USER,
    VIDEOS_HEADER_INVITE_CODE,
    VIDEOS_HEADER_URL,
    VIDEOS_HEADER_REFERENCE_NOTE,
    VIDEOS_HEADER_VIDEO_ID,
    VIDEOS_HEADER_DUPLICATE,
    VIDEOS_HEADER_STATUS
  ]);

  const CONFIG_HEADERS = Object.freeze([
    CONFIG_HEADER_KEY,
    CONFIG_HEADER_VALUE
  ]);

  const LOG_HEADERS = Object.freeze([
    LOG_HEADER_TIME,
    LOG_HEADER_INVITE_CODE,
    LOG_HEADER_ACTION,
    LOG_HEADER_RESULT,
    LOG_HEADER_MESSAGE
  ]);

  const CONFIG_DEFAULTS = Object.freeze({
    [CONFIG_KEY_VERSION]: DEFAULT_VERSION,
    [CONFIG_KEY_DAILY_GOAL]: DEFAULT_DAILY_GOAL,
    [CONFIG_KEY_TREE_LEVEL_1]: DEFAULT_TREE_LEVEL_1,
    [CONFIG_KEY_TREE_LEVEL_2]: DEFAULT_TREE_LEVEL_2,
    [CONFIG_KEY_TREE_LEVEL_3]: DEFAULT_TREE_LEVEL_3
  });

  const VALUE_TYPE_NUMBER = 'number';
  const VALUE_TYPE_STRING = 'string';
  const VALUE_TYPE_BOOLEAN = 'boolean';

  const CONFIG_VALUE_TYPES = Object.freeze({
    [CONFIG_KEY_VERSION]: VALUE_TYPE_NUMBER,
    [CONFIG_KEY_DAILY_GOAL]: VALUE_TYPE_NUMBER,
    [CONFIG_KEY_TREE_LEVEL_1]: VALUE_TYPE_NUMBER,
    [CONFIG_KEY_TREE_LEVEL_2]: VALUE_TYPE_NUMBER,
    [CONFIG_KEY_TREE_LEVEL_3]: VALUE_TYPE_NUMBER
  });

  const SUPPORTED_ACTIONS = Object.freeze([
    ACTION_VERIFY,
    ACTION_SAVE,
    ACTION_PING,
    ACTION_COUNT_JOBS,
    ACTION_GET_JOBS,
    ACTION_UPDATE_JOB
  ]);

  const ENABLED_VALUES = Object.freeze([
    ENABLED_VALUE_TRUE,
    ENABLED_VALUE_ONE,
    ENABLED_VALUE_YES,
    ENABLED_VALUE_ENABLED
  ]);

  const FACEBOOK_DOMAINS = Object.freeze([
    FACEBOOK_DOMAIN_MAIN,
    FACEBOOK_DOMAIN_WWW,
    FACEBOOK_DOMAIN_MOBILE,
    FACEBOOK_DOMAIN_TOUCH,
    FACEBOOK_DOMAIN_FB_WATCH,
    FACEBOOK_DOMAIN_WWW_FB_WATCH
  ]);

  const SHEET_DEFINITIONS = Object.freeze({
    users: Object.freeze({ name: SHEET_USERS, headers: USERS_HEADERS }),
    videos: Object.freeze({ name: SHEET_VIDEOS, headers: VIDEOS_HEADERS }),
    config: Object.freeze({ name: SHEET_CONFIG, headers: CONFIG_HEADERS }),
    log: Object.freeze({ name: SHEET_LOG, headers: LOG_HEADERS })
  });

  return Object.freeze({
    project: Object.freeze({
      name: PROJECT_NAME,
      apiVersion: API_VERSION,
      timeZone: TIME_ZONE
    }),

    http: Object.freeze({
      postMethod: HTTP_METHOD_POST,
      jsonContentType: CONTENT_TYPE_JSON,
      utf8Charset: CHARACTER_SET_UTF8
    }),

    formats: Object.freeze({
      date: DATE_FORMAT,
      time: TIME_FORMAT,
      dateTime: DATETIME_FORMAT
    }),

    request: Object.freeze({
      parameters: Object.freeze({
        action: PARAM_ACTION,
        inviteCode: PARAM_INVITE_CODE,
        url: PARAM_URL,
        note: PARAM_NOTE,
        id: PARAM_ID,
        status: PARAM_STATUS,
        limit: PARAM_LIMIT,
        transcript: PARAM_TRANSCRIPT,
        language: PARAM_LANGUAGE,
        errorMessage: PARAM_ERROR_MESSAGE
      }),

      actions: Object.freeze({
        verify: ACTION_VERIFY,
        save: ACTION_SAVE,
        ping: ACTION_PING,
        countJobs: ACTION_COUNT_JOBS,
        getJobs: ACTION_GET_JOBS,
        updateJob: ACTION_UPDATE_JOB
      }),

      supportedActions: SUPPORTED_ACTIONS
    }),

    sheets: Object.freeze({
      users: SHEET_USERS,
      videos: SHEET_VIDEOS,
      config: SHEET_CONFIG,
      log: SHEET_LOG,
      definitions: SHEET_DEFINITIONS
    }),

    headers: Object.freeze({
      users: Object.freeze({
        inviteCode: USERS_HEADER_INVITE_CODE,
        name: USERS_HEADER_NAME,
        enabled: USERS_HEADER_ENABLED,
        all: USERS_HEADERS
      }),

      videos: Object.freeze({
        date: VIDEOS_HEADER_DATE,
        time: VIDEOS_HEADER_TIME,
        user: VIDEOS_HEADER_USER,
        inviteCode: VIDEOS_HEADER_INVITE_CODE,
        url: VIDEOS_HEADER_URL,
        referenceNote: VIDEOS_HEADER_REFERENCE_NOTE,
        videoId: VIDEOS_HEADER_VIDEO_ID,
        duplicate: VIDEOS_HEADER_DUPLICATE,
        status: VIDEOS_HEADER_STATUS,
        transStatus: VIDEOS_HEADER_TRANS_STATUS,
        transcript: VIDEOS_HEADER_TRANSCRIPT,
        translationChinese: VIDEOS_HEADER_TRANSLATION_CHINESE,
        language: VIDEOS_HEADER_LANGUAGE,
        errorMessage: VIDEOS_HEADER_ERROR_MESSAGE,
        transUpdatedTime: VIDEOS_HEADER_UPDATED_TIME,
        all: VIDEOS_HEADERS
      }),

      config: Object.freeze({
        key: CONFIG_HEADER_KEY,
        value: CONFIG_HEADER_VALUE,
        all: CONFIG_HEADERS
      }),

      log: Object.freeze({
        time: LOG_HEADER_TIME,
        inviteCode: LOG_HEADER_INVITE_CODE,
        action: LOG_HEADER_ACTION,
        result: LOG_HEADER_RESULT,
        message: LOG_HEADER_MESSAGE,
        all: LOG_HEADERS
      })
    }),

    transcriptionStatus: Object.freeze({
      waiting: TRANS_STATUS_WAITING,
      downloading: TRANS_STATUS_DOWNLOADING,
      extracting: TRANS_STATUS_EXTRACTING,
      transcribing: TRANS_STATUS_TRANSCRIBING,
      completed: TRANS_STATUS_COMPLETED,
      failed: TRANS_STATUS_FAILED
    }),

    configKeys: Object.freeze({
      version: CONFIG_KEY_VERSION,
      dailyGoal: CONFIG_KEY_DAILY_GOAL,
      treeLevel1: CONFIG_KEY_TREE_LEVEL_1,
      treeLevel2: CONFIG_KEY_TREE_LEVEL_2,
      treeLevel3: CONFIG_KEY_TREE_LEVEL_3
    }),

    configDefaults: CONFIG_DEFAULTS,
    configValueTypes: CONFIG_VALUE_TYPES,

    valueTypes: Object.freeze({
      number: VALUE_TYPE_NUMBER,
      string: VALUE_TYPE_STRING,
      boolean: VALUE_TYPE_BOOLEAN
    }),

    videoStatus: Object.freeze({
      saved: VIDEO_STATUS_SAVED,
      duplicate: VIDEO_STATUS_DUPLICATE,
      invalidUrl: VIDEO_STATUS_INVALID_URL,
      failed: VIDEO_STATUS_FAILED
    }),

    logResult: Object.freeze({
      success: LOG_RESULT_SUCCESS,
      failed: LOG_RESULT_FAILED
    }),

    booleanValues: Object.freeze({
      trueValue: BOOLEAN_TRUE,
      falseValue: BOOLEAN_FALSE,
      enabledValues: ENABLED_VALUES
    }),

    facebook: Object.freeze({
      domains: FACEBOOK_DOMAINS,
      paths: Object.freeze({
        shareVideo: FACEBOOK_PATH_SHARE_VIDEO,
        reel: FACEBOOK_PATH_REEL,
        watch: FACEBOOK_PATH_WATCH,
        videoPhp: FACEBOOK_PATH_VIDEO_PHP
      }),
      queryKeys: Object.freeze({ videoId: FACEBOOK_VIDEO_QUERY_KEY })
    }),

    rows: Object.freeze({
      header: HEADER_ROW_NUMBER,
      firstData: FIRST_DATA_ROW_NUMBER,
      minimumColumn: MINIMUM_DATA_COLUMN
    }),

    limits: Object.freeze({
      scriptLockTimeoutMs: SCRIPT_LOCK_TIMEOUT_MS,
      inviteCodeMinLength: INVITE_CODE_MIN_LENGTH,
      inviteCodeMaxLength: INVITE_CODE_MAX_LENGTH,
      urlMaxLength: URL_MAX_LENGTH
    }),

    cache: Object.freeze({
      configKey: CACHE_KEY_CONFIG,
      usersKey: CACHE_KEY_USERS,
      expirationSeconds: CACHE_EXPIRATION_SECONDS
    }),

    messages: Object.freeze({
      success: MESSAGE_SUCCESS,
      inviteVerified: MESSAGE_INVITE_VERIFIED,
      videoSaved: MESSAGE_VIDEO_SAVED,
      videoDuplicate: MESSAGE_VIDEO_DUPLICATE,
      invalidJson: MESSAGE_INVALID_JSON,
      actionRequired: MESSAGE_ACTION_REQUIRED,
      actionInvalid: MESSAGE_ACTION_INVALID,
      inviteCodeRequired: MESSAGE_INVITE_CODE_REQUIRED,
      inviteCodeInvalid: MESSAGE_INVITE_CODE_INVALID,
      userDisabled: MESSAGE_USER_DISABLED,
      urlRequired: MESSAGE_URL_REQUIRED,
      urlInvalid: MESSAGE_URL_INVALID,
      videoIdNotFound: MESSAGE_VIDEO_ID_NOT_FOUND,
      internalError: MESSAGE_INTERNAL_ERROR,
      sheetNotFound: MESSAGE_SHEET_NOT_FOUND,
      headerNotFound: MESSAGE_HEADER_NOT_FOUND,
      configNotFound: MESSAGE_CONFIG_NOT_FOUND
    }),

    common: Object.freeze({ emptyString: EMPTY_STRING })
  });
})();
