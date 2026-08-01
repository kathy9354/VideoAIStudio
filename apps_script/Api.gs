/**
 * FB Collector + Video AI Studio
 * 文件：Api.gs
 *
 * 保留 APK：verify / save
 * 新增电脑端：ping / count_jobs / get_jobs / update_job
 */
const FBCollectorApi = (() => {
  const normalize_ = value =>
    String(value == null ? '' : value).trim();

  const getAction_ = requestBody =>
    normalize_(requestBody && requestBody.action).toLowerCase();

  const createError_ = message =>
    FBCollectorUtils.createErrorResponse(message);

  const createSuccess_ = payload =>
    FBCollectorUtils.createSuccessResponse(payload || {});

  const routeRequest_ = requestBody => {
    if (
      !requestBody ||
      typeof requestBody !== 'object' ||
      Array.isArray(requestBody)
    ) {
      return createError_(
        FB_COLLECTOR_CONFIG.messages.invalidJson
      );
    }

    const action = getAction_(requestBody);
    const actions = FB_COLLECTOR_CONFIG.request.actions;

    if (!action) {
      return createError_(
        FB_COLLECTOR_CONFIG.messages.actionRequired
      );
    }

    if (action === actions.verify) {
      return FBCollectorUserService.verifyInvite(
        requestBody.inviteCode
      );
    }

    if (action === actions.save) {
      return FBCollectorVideoService.saveVideo(
        requestBody.inviteCode,
        requestBody.url,
        requestBody.note
      );
    }

    if (action === actions.ping) {
      return createSuccess_({
        message: 'pong',
        apiVersion: FB_COLLECTOR_CONFIG.project.apiVersion
      });
    }

    if (action === actions.countJobs) {
      return FBCollectorTranscriptionService.countWaitingJobs();
    }

    if (action === actions.getJobs) {
      return FBCollectorTranscriptionService.getJobs(
        requestBody.status,
        requestBody.limit
      );
    }

    if (action === actions.updateJob) {
      return FBCollectorTranscriptionService.updateJob(
        requestBody
      );
    }

    return createError_(
      FB_COLLECTOR_CONFIG.messages.actionInvalid
    );
  };

  const handleRequest_ = requestBody => {
    const action = getAction_(requestBody) || 'UNKNOWN';
    let response;

    try {
      response = routeRequest_(requestBody);

      FBCollectorUtils.safeWriteLog(
        normalize_(requestBody && requestBody.inviteCode),
        action,
        Boolean(response && response.success === true),
        JSON.stringify(response)
      );

      return response;
    } catch (error) {
      FBCollectorUtils.safeWriteLog(
        normalize_(requestBody && requestBody.inviteCode),
        action,
        false,
        FBCollectorUtils.serializeError(error)
      );

      return createError_(
        FBCollectorUtils.getErrorMessage(
          error,
          FB_COLLECTOR_CONFIG.messages.internalError
        )
      );
    }
  };

  const handlePost_ = eventObject => {
    try {
      const requestBody =
        FBCollectorUtils.parseJsonRequest(eventObject);

      return FBCollectorUtils.toJsonOutput(
        handleRequest_(requestBody)
      );
    } catch (error) {
      FBCollectorUtils.safeWriteLog(
        '',
        'UNKNOWN',
        false,
        FBCollectorUtils.serializeError(error)
      );

      return FBCollectorUtils.toJsonOutput(
        createError_(
          FBCollectorUtils.getErrorMessage(
            error,
            FB_COLLECTOR_CONFIG.messages.invalidJson
          )
        )
      );
    }
  };

  return Object.freeze({
    handlePost: eventObject => handlePost_(eventObject),
    handleRequest: requestBody => handleRequest_(requestBody),
    routeRequest: requestBody => routeRequest_(requestBody)
  });
})();
