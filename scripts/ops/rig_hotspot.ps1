param([ValidateSet('On','Off','Status')][string]$Action = 'Status')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringAccessPointConfiguration, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
function Wait-RigAsync($Operation, [Type]$ResultType) {
    if ($null -eq $ResultType) {
        $method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and -not $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' } | Select-Object -First 1
        $task = $method.Invoke($null, @($Operation))
    } else {
        $method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
        $task = $method.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    }
    if (-not $task.Wait(30000)) { throw 'Hotspot operation timed out; inspect its state before retrying.' }
    $task.GetAwaiter().GetResult()
}
$profile = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile()
if ($null -eq $profile -or [string]$profile.GetNetworkConnectivityLevel() -ne 'InternetAccess') { throw 'Connect the laptop to working internet first.' }
$manager = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($profile)
$config = $manager.GetCurrentAccessPointConfiguration()
if ($Action -in @('On','Off') -and $config.Ssid -ne 'CookingRig') { throw 'Configured hotspot name differs from CookingRig; refusing to change an unrelated network.' }
if ($Action -eq 'On') {
    if ([string]$manager.TetheringOperationalState -eq 'Off') {
        $result = Wait-RigAsync ($manager.StartTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
        if ([string]$result.Status -ne 'Success') { throw ('Hotspot start failed: ' + [string]$result.Status) }
    }
}
if ($Action -eq 'Off' -and [string]$manager.TetheringOperationalState -ne 'Off') {
    # Caller must finish Pi shutdown before removing its network connection.
    $result = Wait-RigAsync ($manager.StopTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
    if ([string]$result.Status -ne 'Success') { throw ('Hotspot stop failed: ' + [string]$result.Status) }
    if ([string]$manager.TetheringOperationalState -ne 'Off') { throw 'Hotspot stop returned, but Off state is not confirmed.' }
}
$config = $manager.GetCurrentAccessPointConfiguration()
[pscustomobject]@{Ssid=$config.Ssid; State=[string]$manager.TetheringOperationalState; Band=[string]$config.Band; Authentication=[string]$config.AuthenticationKind; Clients=$manager.ClientCount; ClientDevices=@($manager.GetTetheringClients() | ForEach-Object { [pscustomobject]@{Mac=$_.MacAddress; Addresses=@($_.HostNames | ForEach-Object { $_.CanonicalName })} }); Upstream=$profile.ProfileName; Connectivity=[string]$profile.GetNetworkConnectivityLevel()} | ConvertTo-Json -Depth 5
