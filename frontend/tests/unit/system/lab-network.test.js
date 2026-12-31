import { describe, expect, it } from 'vitest'
import { engineBaseUrl } from '@/utils/system/network'
import {
  DEMO_ACTIONS, HELP_PACKAGE_FALLBACK, helpPackageFileName, labNetworkLinks, labNetworkOn
} from '@/utils/system/support'

describe('engine address in the lab network', () => {
  it('uses the computer of the page instead of localhost', () => {
    expect(engineBaseUrl('http://localhost:8001', '192.168.1.20')).toBe('http://192.168.1.20:8001/')
    expect(engineBaseUrl('http://localhost:8001/', 'localhost')).toBe('http://localhost:8001/')
    expect(engineBaseUrl('http://lab-pc:8001', '192.168.1.20')).toBe('http://lab-pc:8001/')
    expect(engineBaseUrl('', '')).toBe('http://localhost:8001/')
  })
})

describe('lab network in the app', () => {
  it('shows the addresses only while the lab network is on, and only http addresses', () => {
    expect(labNetworkLinks(null)).toEqual([])
    expect(labNetworkLinks({ lab_network: { on: false, addresses: ['http://192.168.1.20:8000'] } })).toEqual([])
    const user = { lab_network: { on: true, addresses: ['http://192.168.1.20:8000', 'javascript:alert(1)', 'http://10.0.0.5:8000/', 5, 'http://a b'] } }
    expect(labNetworkLinks(user)).toEqual(['http://192.168.1.20:8000', 'http://10.0.0.5:8000/'])
    expect(labNetworkOn(user)).toBe(true)
    expect(labNetworkOn({ lab_network: { on: true, addresses: [] } })).toBe(true)
    expect(labNetworkOn({})).toBe(false)
  })
})

describe('help package and demo study', () => {
  it('keeps the name of the server and nothing else', () => {
    expect(helpPackageFileName('attachment; filename="EEG-Framework-Help-Package_2026-11-25_15-00.zip"'))
      .toBe('EEG-Framework-Help-Package_2026-11-25_15-00.zip')
    expect(helpPackageFileName('attachment; filename=EEG-Framework-Help-Package_2026-11-25_15-00.zip'))
      .toBe('EEG-Framework-Help-Package_2026-11-25_15-00.zip')
    expect(helpPackageFileName('attachment; filename="../../evil.exe"')).toBe(HELP_PACKAGE_FALLBACK)
    expect(helpPackageFileName(undefined)).toBe(HELP_PACKAGE_FALLBACK)
  })

  it('asks the server for three things only', () => {
    expect(DEMO_ACTIONS).toEqual(['create', 'reset', 'delete'])
  })
})
