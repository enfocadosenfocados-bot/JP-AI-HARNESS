/** @type {import('electron-builder').Configuration} */
module.exports = {
  appId: 'com.andromeda.os',
  publish: [
    {
      provider: 'github',
      owner: 'enfocadosenfocados-bot',
      repo: 'JP-AI-HARNESS'
    }
  ],
  productName: 'ANDROMEDA OS',
  directories: {
    buildResources: 'resources/build',
    output: 'dist'
  },
  files: [
    'out/**/*',
    'package.json',
    '!**/node_modules/*/{CHANGELOG.md,README.md,README,readme.md,readme}',
    '!**/*.map'
  ],
  asar: true,
  extraResources: [
    {
      from: 'resources/bin',
      to: 'bin',
      filter: ['**/*']
    }
  ],
  npmRebuild: false,
  win: {
    target: [{ target: 'nsis', arch: ['x64'] }],
    icon: 'resources/build/icon.ico'
  },
  nsis: {
    oneClick: false,
    allowToChangeInstallationDirectory: true,
    artifactName: 'ANDROMEDA-OS-Setup-${version}.${ext}',
    shortcutName: 'ANDROMEDA OS'
  },
  mac: {
    target: [{ target: 'dmg', arch: ['arm64'] }],
    icon: 'resources/build/icon.icns',
    identity: null
  },
  dmg: {
    artifactName: 'ANDROMEDA-OS-${version}.${ext}'
  },
  linux: {
    target: [{ target: 'AppImage', arch: ['x64'] }],
    icon: 'resources/build/icon.png',
    category: 'Development',
    executableName: 'andromeda-os'
  },
  appImage: {
    artifactName: 'ANDROMEDA-OS-${version}.${ext}'
  }
}
