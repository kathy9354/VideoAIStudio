/**
 * Video AI Studio
 * 文件：TranscriptionService.gs
 *
 * 功能：
 * 1. 统计 Videos 表中全部 Trans_Status = Waiting 的任务数量。
 * 2. 分批读取 Waiting 任务。
 * 3. 根据 VideoID 回写状态、转写原文、语言、错误信息和更新时间。
 *
 * 说明：
 * - 不修改 APK 原有 verify / save 逻辑。
 * - 依赖 Config.gs 中已经定义：
 *   headers.videos.videoId
 *   headers.videos.url
 *   headers.videos.transStatus
 *   headers.videos.transcript
 *   headers.videos.language
 *   headers.videos.errorMessage
 *   headers.videos.transUpdatedTime
 *   transcriptionStatus.waiting
 */
const FBCollectorTranscriptionService = (() => {
  const SHEET_NAME =
    FB_COLLECTOR_CONFIG.sheets.videos;

  const HEADER_ROW =
    FB_COLLECTOR_CONFIG.rows.header;

  const FIRST_DATA_ROW =
    FB_COLLECTOR_CONFIG.rows.firstData;

  const H =
    FB_COLLECTOR_CONFIG.headers.videos;

  const S =
    FB_COLLECTOR_CONFIG.transcriptionStatus;

  /**
   * 将任意值转换成去除首尾空格的字符串。
   */
  const normalize_ = value =>
    String(
      value == null
        ? ''
        : value
    ).trim();

  /**
   * 获取 Videos 工作表。
   */
  const getSheet_ = () => {
    const sheet =
      SpreadsheetApp
        .getActiveSpreadsheet()
        .getSheetByName(
          SHEET_NAME
        );

    if (!sheet) {
      throw new Error(
        `Sheet not found: ${SHEET_NAME}`
      );
    }

    return sheet;
  };

  /**
   * 读取第一行表头并建立：
   * 表头名称 -> 列号
   */
  const getHeaderMap_ = sheet => {
    const lastColumn =
      Math.max(
        sheet.getLastColumn(),
        1
      );

    const headers = sheet
      .getRange(
        HEADER_ROW,
        1,
        1,
        lastColumn
      )
      .getDisplayValues()[0];

    const map = {};

    headers.forEach(
      (header, index) => {
        const name =
          normalize_(header);

        if (name) {
          map[name] =
            index + 1;
        }
      }
    );

    return map;
  };

  /**
   * 如果表头不存在，就在最后新建一列。
   */
  const ensureHeader_ = (
    sheet,
    map,
    headerName
  ) => {
    if (map[headerName]) {
      return map[headerName];
    }

    const newColumn =
      Math.max(
        sheet.getLastColumn(),
        0
      ) + 1;

    sheet
      .getRange(
        HEADER_ROW,
        newColumn
      )
      .setValue(
        headerName
      );

    map[headerName] =
      newColumn;

    return newColumn;
  };

  /**
   * 检查必须存在的列，
   * 并自动创建可选写回列。
   */
  const prepareColumns_ = sheet => {
    const map =
      getHeaderMap_(sheet);

    const requiredExisting = [
      H.videoId,
      H.url,
      H.transStatus,
      H.transcript
    ];

    requiredExisting.forEach(
      name => {
        if (!map[name]) {
          throw new Error(
            `Required header not found: ${name}`
          );
        }
      }
    );

    ensureHeader_(
      sheet,
      map,
      H.language
    );

    ensureHeader_(
      sheet,
      map,
      H.errorMessage
    );

    ensureHeader_(
      sheet,
      map,
      H.transUpdatedTime
    );

    return map;
  };

  /**
   * 限制每批读取数量为 1 到 100。
   */
  const normalizeLimit_ = value => {
    const number =
      Number(value);

    if (!Number.isFinite(number)) {
      return 10;
    }

    return Math.max(
      1,
      Math.min(
        100,
        Math.floor(number)
      )
    );
  };

  /**
   * 统计全部 Waiting 任务数量。
   */
  const countWaitingJobs_ = () => {
    const sheet =
      getSheet_();

    const map =
      prepareColumns_(sheet);

    const lastRow =
      sheet.getLastRow();

    if (
      lastRow <
      FIRST_DATA_ROW
    ) {
      return {
        success: true,
        total: 0
      };
    }

    const statusColumn =
      map[H.transStatus];

    const statusValues = sheet
      .getRange(
        FIRST_DATA_ROW,
        statusColumn,
        lastRow -
          FIRST_DATA_ROW +
          1,
        1
      )
      .getDisplayValues();

    const waitingStatus =
      normalize_(
        S.waiting
      ).toLowerCase();

    let total = 0;

    statusValues.forEach(
      row => {
        const status =
          normalize_(
            row[0]
          ).toLowerCase();

        if (
          status ===
          waitingStatus
        ) {
          total += 1;
        }
      }
    );

    return {
      success: true,
      total
    };
  };

  /**
   * 读取一批指定状态的任务。
   */
  const getJobs_ = (
    status,
    limit
  ) => {
    const sheet =
      getSheet_();

    const map =
      prepareColumns_(sheet);

    const lastRow =
      sheet.getLastRow();

    const wantedStatus =
      normalize_(status) ||
      S.waiting;

    const maxJobs =
      normalizeLimit_(limit);

    if (
      lastRow <
      FIRST_DATA_ROW
    ) {
      return {
        success: true,
        jobs: [],
        count: 0
      };
    }

    const lastColumn =
      sheet.getLastColumn();

    const values = sheet
      .getRange(
        FIRST_DATA_ROW,
        1,
        lastRow -
          FIRST_DATA_ROW +
          1,
        lastColumn
      )
      .getDisplayValues();

    const jobs = [];

    for (
      let index = 0;
      index < values.length;
      index += 1
    ) {
      if (
        jobs.length >=
        maxJobs
      ) {
        break;
      }

      const row =
        values[index];

      const currentStatus =
        normalize_(
          row[
            map[
              H.transStatus
            ] - 1
          ]
        );

      if (
        currentStatus
          .toLowerCase() !==
        wantedStatus
          .toLowerCase()
      ) {
        continue;
      }

      const id =
        normalize_(
          row[
            map[
              H.videoId
            ] - 1
          ]
        );

      const url =
        normalize_(
          row[
            map[
              H.url
            ] - 1
          ]
        );

      if (
        !id ||
        !url
      ) {
        continue;
      }

      jobs.push({
        id,
        url,
        status:
          currentStatus,
        rowNumber:
          FIRST_DATA_ROW +
          index
      });
    }

    return {
      success: true,
      jobs,
      count: jobs.length
    };
  };

  /**
   * 根据 VideoID 查找工作表行号。
   */
  const findRowById_ = (
    sheet,
    map,
    jobId
  ) => {
    const lastRow =
      sheet.getLastRow();

    if (
      lastRow <
      FIRST_DATA_ROW
    ) {
      return 0;
    }

    const idValues = sheet
      .getRange(
        FIRST_DATA_ROW,
        map[H.videoId],
        lastRow -
          FIRST_DATA_ROW +
          1,
        1
      )
      .getDisplayValues();

    const wantedId =
      normalize_(jobId);

    for (
      let index = 0;
      index <
        idValues.length;
      index += 1
    ) {
      if (
        normalize_(
          idValues[index][0]
        ) ===
        wantedId
      ) {
        return (
          FIRST_DATA_ROW +
          index
        );
      }
    }

    return 0;
  };

  /**
   * 回写任务状态和转写结果。
   */
  const updateJob_ = payload => {
    const id =
      normalize_(
        payload &&
        (
          payload.id ||
          payload.jobId ||
          payload.job_id
        )
      );

    const status =
      normalize_(
        payload &&
        payload.status
      );

    if (!id) {
      return {
        success: false,
        message:
          'Job id is required'
      };
    }

    if (!status) {
      return {
        success: false,
        message:
          'Status is required'
      };
    }

    const sheet =
      getSheet_();

    const map =
      prepareColumns_(sheet);

    const rowNumber =
      findRowById_(
        sheet,
        map,
        id
      );

    if (!rowNumber) {
      return {
        success: false,
        message:
          `Job not found: ${id}`
      };
    }

    sheet
      .getRange(
        rowNumber,
        map[
          H.transStatus
        ]
      )
      .setValue(
        status
      );

    if (
      Object.prototype
        .hasOwnProperty.call(
          payload,
          'transcript'
        )
    ) {
      const transcript =
        payload.transcript == null
          ? ''
          : String(
              payload.transcript
            );

      sheet
        .getRange(
          rowNumber,
          map[
            H.transcript
          ]
        )
        .setNumberFormat('@')
        .setValue(
          transcript
        );
    }

    if (
      Object.prototype
        .hasOwnProperty.call(
          payload,
          'language'
        )
    ) {
      sheet
        .getRange(
          rowNumber,
          map[
            H.language
          ]
        )
        .setValue(
          normalize_(
            payload.language
          )
        );
    }

    if (
      Object.prototype
        .hasOwnProperty.call(
          payload,
          'errorMessage'
        )
    ) {
      const errorMessage =
        payload.errorMessage == null
          ? ''
          : String(
              payload.errorMessage
            );

      sheet
        .getRange(
          rowNumber,
          map[
            H.errorMessage
          ]
        )
        .setValue(
          errorMessage
        );
    }

    sheet
      .getRange(
        rowNumber,
        map[
          H.transUpdatedTime
        ]
      )
      .setValue(
        new Date()
      );

    return {
      success: true,
      message:
        'Job updated',
      id,
      status,
      rowNumber,
      transcriptColumn:
        map[
          H.transcript
        ],
      statusColumn:
        map[
          H.transStatus
        ]
    };
  };

  /**
   * 公开接口。
   */
  return Object.freeze({
    countWaitingJobs: () =>
      countWaitingJobs_(),

    getJobs: (
      status,
      limit
    ) =>
      getJobs_(
        status,
        limit
      ),

    updateJob: payload =>
      updateJob_(
        payload
      )
  });
})();
