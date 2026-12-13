# jtag访问验证记录



## 一、SOC JTAG

### 1. 访问efuse

#### 1.1 emu上验证：

1. user.tcl中force efuse_data信号，需要release该信号。

![img_v3_0214h_2019beab-4005-4017-a490-a08b3737e8bg](jtag.assets/img_v3_0214h_2019beab-4005-4017-a490-a08b3737e8bg.jpg)

release hw_top.dut[0].dut.u_grace_top.u_AIGCIC_TOP_ss.u_AIGCIC_IMC_top.u_AIGCIC_efuse_wrapper.u_AIGCIC_efuse_control.u_efuse_10kb.fuse_data[16383:0]

![image-20260813134422869](jtag.assets/image-20260813134422869.png)

 2. 选通soc jtag通路：run_ixcom.tcl中

    ```
    force hw_top.jtag_sel 1
    ```

 3. user.tcl中修改strap pin，选通jtag访问efuse通路

    ```
    "otp_mode_sel"             20  1  1
    "jtag_tap_en_sel_bit0"     21  1  1
    ```

 4. 版本启动后，远程连接jtag主机

    ```
    192.168.80.169 用户名administrator 密码123456
    ```

 5. trace32中执行脚本，soc_efuse_jtag.cmm

    ```
    DO "C:\Users\Administrator\Desktop\jtag\soc_efuse_jtag.cmm" READ 0 0	# 读第0行32bit数据
    DO "C:\Users\Administrator\Desktop\jtag\soc_efuse_jtag.cmm" WRITE 0 1	# 写第0行，第一列bit
    ```

 6. 测试结果

![image-20260813141305408](jtag.assets/image-20260813141305408.png)

注意：

- EMU上，jtag速率最大可设置为25KHz
- 脚本已修改支持入参为十进制

#### 1.2 haps上验证

1. 选通soc jtag

   ```
   # 0：imc; 1: soc; 2: cp
   signal force -name haps_top.fpga_jtag_sel[1:0] -value 2'b01
   ```

2. 选通efuse

   ```
   signal force -name haps_top.u_AIGCIC_TOP.u_AIGCIC_IMC_top.u_AIGC_IMC_iomux_top.jtag_tap_en_sel[4:0] -value 5'b00001
   
   # 0: regbank访问efuse; 1: jtag访问efuse
   signal force -name haps_top.u_AIGCIC_TOP.u_AIGCIC_IMC_top.u_AIGC_IMC_iomux_top.otp_mode_sel -value 1'b1
   
   ```

3. 执行脚本soc_efuse_jtag.cmm

   ```
   DO "C:\Users\Administrator\Desktop\jtag\soc_efuse_jtag.cmm" READ 0 0	# 读第0行32bit数据
   DO "C:\Users\Administrator\Desktop\jtag\soc_efuse_jtag.cmm" WRITE 0 1	# 写第0行，第一列bit
   ```

### 2. 访问soc regbank

#### 2.1 emu

```
# 选通soc jtag
force hw_top.jtag_sel 1

# strap pin选通regbank通路
"jtag_tap_en_sel_bit1"     21  1  1

# 远程连接
192.168.80.169 用户名administrator 密码123456

# 执行脚本
DO "C:\Users\Administrator\Desktop\jtag\soc_jtag_reg.cmm" READ 0x4000000 
DO "C:\Users\Administrator\Desktop\jtag\soc_jtag_reg.cmm" WRITE 0x4000000 0x12345678
```

#### 2.2 haps

```
# 选通soc jtag
signal force -name haps_top.fpga_jtag_sel[1:0] -value 2'b01

# strap pin选通regbank通路
signal force -name haps_top.u_AIGCIC_TOP.u_AIGCIC_IMC_top.u_AIGC_IMC_iomux_top.jtag_tap_en_sel[4:0] -value 5'b00010

# 执行脚本
DO "C:\Users\Administrator\Desktop\jtag\soc_jtag_reg.cmm" READ 0x4000000 
DO "C:\Users\Administrator\Desktop\jtag\soc_jtag_reg.cmm" WRITE 0x4000000 0x12345678
```


## 二、IMC JTAG
