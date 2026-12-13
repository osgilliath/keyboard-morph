# keyboard-morph

this script bypasses the Gigabyte Control Center in my laptop and controls the keyboard backlight and matches it to the colors on the screen

kinda like this:

![demo vid](assets/demovid.mp4)

this also comes up as a system tray icon so that you can turn it on and off and adjust the brightness.

kinda like this:

![sys tray](assets/systray.png)

> [!NOTE]
> for now this is for a select few laptops with a 1-zone RGB keyboard and for windows only, but will soon drop a version for linux, as this idea originally came up when i couldn't control my keyboard backlight in my *endeavourOS* setup.

and the project name is an obvious reference to the x-man morph (or changeling).

## how to use

- download the [main](morphtray.py) file.
- change the dll_path, explained in [check compatibiilty](#check-compatibility)
- double click it, and give administrator permission.
- control it using the system tray icon.

## check compatibility

- your laptop must run windows (for now).
- run the following code in your powershell:

```powershell
$service = Get-Service -Name "CCDCHUService" -ErrorAction SilentlyContinue
$acpi    = Get-PnpDevice -InstanceId "*CLV0001*" -ErrorAction SilentlyContinue
$dll     = Get-ChildItem -Path "C:\Windows\System32", "C:\Program Files", "C:\Program Files (x86)" -Filter "InsydeDCHU.dll" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1

[PSCustomObject]@{
    CCDCHUService  = if ($service) { $service.Status } else { "Missing" }
    Clevo_ACPI_Dev = if ($acpi)    { $acpi.Status }    else { "Missing" }
    InsydeDCHU_DLL = if ($dll)     { $dll.FullName }   else { "Missing" }
} | Format-List
```

- If `CCDCHUService` shows Running, `Clevo_ACPI_Dev` shows OK, and `InsydeDCHU_DLL` prints a valid file path, the system has the right driver stack. If any of the three say Missing, the laptop does not use the Insyde DCHU interface and won't work with this script.

- copy the first path that ends with `InsydeDCHU.dll` and paste it in [morphtray.py](morphtray.py), line 23.

## credits

to some awesome developers who decompiled Clevo Control Center 3.0 and documented the interfaces.

[CppKeyboardColour](https://github.com/DeviceIoControl/CppKeyboardColour)

[CustomClevoController](https://github.com/farukborann/custom-clevo-laptop-controller-windows-app)

[OpenControlCenter](https://github.com/AlberttFrgk/OpenControlCenter)

peace.

