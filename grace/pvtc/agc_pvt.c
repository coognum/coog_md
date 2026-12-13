/******************************************************************************
# Copyright (c) AIGCIC Technology Co., Ltd.
# All rights reserved.
#
# Change Logs:
# Date           Author       Notes
# 2025-02-20     msy          initial version
 ******************************************************************************/
#include <rtthread.h>
#include "log.h"
#include "hal_drv_usart.h"
#include "hal_usart.h"
#include "agc_cli.h"
#include "agc_cm.h"
#include "hal_drv_pvtc.h"
#include "hal_pvtc.h"

#define PVT_CMD_OPT                 "ho:p:::d:"
#define PVT_ARG_MAX                 (4)
#define PVT_OPT_MAX                 (6)
#define PVT_P_MAX                   (0xffff)
#define PVT_V_MAX                   (RT_UINT32_MAX)
#define PVT_SWITCH_MAX              (3)
#define PVT_LOOP_MAX                (1)
#define PVT_OPT_INDEX               (0)
#define PVT_P_INDEX                 (1)
#define PVT_V_INDEX                 (3)

#define PVT_GET_TEMP                (0)
#define PVT_GET_TEMP_MATCH          (0x3)
#define PVT_GET_VOL                 (1)
#define PVT_GET_VOL_MATCH           (0x3)
#define PVT_GET_PROCESS             (2)
#define PVT_GET_PROCESS_MATCH       (0x3)
#define PVT_SET_TIMING              (3)
#define PVT_SET_TIMING_MATCH        (BIT(AGC_CM_BIT0) | BIT(AGC_CM_BIT1) | BIT(AGC_CM_BIT2))  // -o -p -d
#define PVT_SET_HW_LOOP             (4)
#define PVT_SET_HW_LOOP_MATCH       (BIT(AGC_CM_BIT0) | BIT(AGC_CM_BIT1) | BIT(AGC_CM_BIT2))
#define PVT_SET_AVG_SAMPLE          (5)
#define PVT_SET_AVG_SAMPLE_MATCH    (BIT(AGC_CM_BIT0) | BIT(AGC_CM_BIT1) | BIT(AGC_CM_BIT2))

#define PVT_OPT_FUN_INDEX           (0)
#define PVT_PVT_ID_INDEX            (1)
#define PVT_PROBE_ID_INDEX          (2)
#define PVT_SET_VALUE_INDEX         (2)


static void agc_pvt_help(void)
{
#ifdef BSP_CLI_WITH_HELP
    rt_kprintf("OPTIONS:\n");
    rt_kprintf("   -o  operation\n");
    rt_kprintf("       0-get temp\n");
    rt_kprintf("       1-get voltage\n");
    rt_kprintf("       2-get process\n");
    rt_kprintf("       3-set timing\n");
    rt_kprintf("       4-set hw_loop\n");
    rt_kprintf("       5-set avg sample\n");
    rt_kprintf("   -p  parameter (select pvt and probe)\n");
    rt_kprintf("       -pvt id  -probe id\n");
    rt_kprintf("   -d  data/value (for set operations)\n");
#endif
    return;
}

static rt_uint32_t agc_pvt_get_temperature(agc_cm_input_para_t *input_args)
{
    rt_uint32_t ret = RT_EOK;
    rt_uint64_t data = 0;
    hal_pvtc_ctrl_cmd_t cmd = {0};

    rt_uint32_t pvt_id = input_args->option_buffer[PVT_PVT_ID_INDEX];
    rt_uint32_t probe_id = input_args->option_buffer[PVT_PROBE_ID_INDEX];

    cmd.operation = PVTC_CMD_GET_TEMPERATURE;
    cmd.args.pvtc_id = pvt_id;
    cmd.args.pvt_args.probe_id = probe_id;

    ret = hal_pvt_ctrl(&cmd);
    if (ret)
    {
        rt_kprintf("agc_pvt_get_temperature failed\n");
    }
    data = cmd.args.pvt_args.data;
    rt_kprintf("PVT temperature: 0x%llx\n", data);
    return ret;
}

static rt_uint32_t agc_pvt_get_voltage(agc_cm_input_para_t *input_args)
{
    rt_uint32_t ret = RT_EOK;
    rt_uint64_t data = 0;
    hal_pvtc_ctrl_cmd_t cmd = {0};
    rt_uint32_t pvt_id = input_args->option_buffer[PVT_PVT_ID_INDEX];
    rt_uint32_t probe_id = input_args->option_buffer[PVT_PROBE_ID_INDEX];

    cmd.operation = PVTC_CMD_GET_VOLTAGE;
    cmd.args.pvtc_id = pvt_id;
    cmd.args.pvt_args.probe_id = probe_id;

    ret = hal_pvt_ctrl(&cmd);
    if (ret == RT_EOK)
    {
        data = cmd.args.pvt_args.data;
        rt_kprintf("PVT voltage: 0x%llx\n", data);
    }
    return ret;
}

static rt_uint32_t agc_pvt_get_process(agc_cm_input_para_t *input_args)
{
    rt_uint32_t ret = RT_EOK;
    rt_uint64_t data = 0;
    hal_pvtc_ctrl_cmd_t cmd = {0};
    rt_uint32_t pvt_id = input_args->option_buffer[PVT_PVT_ID_INDEX];
    
    cmd.operation = PVTC_CMD_GET_PROCCESS;
    cmd.args.pvtc_id = pvt_id;

    ret = hal_pvt_ctrl(&cmd);
    if (ret == RT_EOK)
    {
        data = cmd.args.pvt_args.data;
        rt_kprintf("PVT process: 0x%llx\n", data);
    }
    return ret;
}

static rt_uint32_t agc_pvt_set_timing(agc_cm_input_para_t *input_args)
{
    rt_uint32_t ret = RT_EOK;
    hal_pvtc_ctrl_cmd_t cmd = {0};
    rt_uint32_t pvt_id = input_args->option_buffer[PVT_PVT_ID_INDEX];
    rt_uint32_t set_timing = input_args->option_buffer[PVT_V_INDEX];

    cmd.operation = PVTC_CMD_SET_TIMING;
    cmd.args.pvtc_id = pvt_id;
    cmd.args.pvt_args.set_timing.reg_value = set_timing;

    ret = hal_pvt_ctrl(&cmd);
    if(ret != RT_EOK)
    {
        rt_kprintf("set timing failed! ret:%d\n", ret);
    }
    return ret;
}

static rt_uint32_t agc_pvt_set_hw_loop(agc_cm_input_para_t *input_args)
{
    rt_uint32_t ret = RT_EOK;
    hal_pvtc_ctrl_cmd_t cmd = {0};
    rt_uint32_t pvt_id = input_args->option_buffer[PVT_PVT_ID_INDEX];
    rt_uint32_t value = input_args->option_buffer[PVT_V_INDEX];
    rt_bool_t hw_loop_en;

    if (value > PVT_LOOP_MAX)
    {
        rt_kprintf("set hw loop value must be 0 or 1!\n");
        return RT_EINVAL;
    }
    hw_loop_en = value ? RT_TRUE : RT_FALSE;

    cmd.operation = PVTC_CMD_SET_HW_LOOP;
    cmd.args.pvtc_id = pvt_id;
    cmd.args.pvt_args.hw_loop_en = hw_loop_en;

    ret = hal_pvt_ctrl(&cmd);
    if(ret != RT_EOK)
    {
        rt_kprintf("set hw loop failed! ret:%d\n", ret);
    }
    return ret;
}

static rt_uint32_t agc_pvt_set_avg_sample(agc_cm_input_para_t *input_args)
{
    rt_uint32_t ret = RT_EOK;
    hal_pvtc_ctrl_cmd_t cmd = {0};
    rt_uint32_t pvt_id = input_args->option_buffer[PVT_PVT_ID_INDEX];
    rt_uint32_t avg_mode = input_args->option_buffer[PVT_V_INDEX];

    if (avg_mode > PVT_SWITCH_MAX)
    {
        rt_kprintf("max avg sample value is 3\n");
        return RT_EINVAL;
    }

    cmd.operation = PVTC_CMD_SET_AVG_SAMPLE;
    cmd.args.pvtc_id = pvt_id;
    cmd.args.pvt_args.avg_mode = avg_mode;

    ret = hal_pvt_ctrl(&cmd);
    if(ret != RT_EOK)
    {
        rt_kprintf("set avg sample failed! ret:%d\n", ret);
    }
    return ret;
}

static rt_uint32_t agc_pvt_ctrl(agc_cm_input_para_t *input_args)
{
    rt_err_t ret = RT_EOK;
    rt_uint32_t opt = input_args->option_buffer[PVT_OPT_FUN_INDEX];
    switch (opt)
    {
    case PVT_GET_TEMP:
        agc_pvt_get_temperature(input_args);
        break;
    case PVT_GET_VOL:
        agc_pvt_get_voltage(input_args);
        break;
    case PVT_GET_PROCESS:
        agc_pvt_get_process(input_args);
        break;
    case PVT_SET_TIMING:
        agc_pvt_set_timing(input_args);
        break;
    case PVT_SET_HW_LOOP:
        agc_pvt_set_hw_loop(input_args);
        break;
    case PVT_SET_AVG_SAMPLE:
        agc_pvt_set_avg_sample(input_args);
        break;
    default:
        rt_kprintf("Invalid operation");
        ret = RT_EINVAL;
        break;
    }
    return ret;
}

static const agc_cm_parse_tbl_t pvt_parse_tbl[] = {
    {'o', AGC_CM_DEC,  AGC_CM_BIT0,  PVT_OPT_INDEX, AGC_CM_UNINT, 0, PVT_OPT_MAX},
    {'p', AGC_CM_HEX,  AGC_CM_BIT1,  PVT_P_INDEX  , AGC_CM_UNINT, 0, PVT_P_MAX},
    {'d', AGC_CM_HEX,  AGC_CM_BIT2,  PVT_V_INDEX  , AGC_CM_UNINT, 0, PVT_V_MAX}
};

static const agc_cm_cmd_tbl_t pvt_cmd_tbl[] = {
    {PVT_GET_TEMP,     PVT_GET_TEMP_MATCH,        RT_NULL, agc_pvt_ctrl, "agc pvt -o 0 -p <pvt_id> <probe_id>"},
    {PVT_GET_VOL,      PVT_GET_VOL_MATCH,         RT_NULL, agc_pvt_ctrl, "agc pvt -o 1 -p <pvt_id> <probe_id>"},
    {PVT_GET_PROCESS,  PVT_GET_PROCESS_MATCH,     RT_NULL, agc_pvt_ctrl, "agc pvt -o 2 -p <pvt_id> <probe_id>"},
    {PVT_SET_TIMING,   PVT_SET_TIMING_MATCH,      RT_NULL, agc_pvt_ctrl, "agc pvt -o 3 -p <pvt_id> -d <value>"},
    {PVT_SET_HW_LOOP,  PVT_SET_HW_LOOP_MATCH,     RT_NULL, agc_pvt_ctrl, "agc pvt -o 4 -p <pvt_id> -d <value>"},
    {PVT_SET_AVG_SAMPLE,PVT_SET_AVG_SAMPLE_MATCH, RT_NULL, agc_pvt_ctrl, "agc pvt -o 5 -p <pvt_id> -d <value>"},
};

agc_parse_long_t pvt_longopts[] = {
    {'help',      'h', AGC_PARSE_NONE},
    {"operation", 'o', AGC_PARSE_REQUIRED},
    {"parameter", 'p', AGC_PARSE_MULTIPLE},
    {"data",      'd', AGC_PARSE_REQUIRED},
};

static rt_err_t agc_pvt(agc_cm_dev_info_t *info)
{
    AGC_CM_DEV_REGISTER(info,
                        PVT_CMD_OPT,      /* short opt */
                        PVT_ARG_MAX, 
                        pvt_parse_tbl,
                        pvt_longopts,     /* long opt */
                        pvt_cmd_tbl, 
                        "pvtc",
                        agc_pvt_help);
    return RT_EOK;
}
AGC_CLI_DEV_CMD_DECLARE(pvt, "Management usart function", agc_pvt);
