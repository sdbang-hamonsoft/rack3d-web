export type ThemeMode = 'dark' | 'light'

/** 저장된 화면 테마. 없거나 저장소를 못 쓰면 다크. */
export function readSavedTheme(): ThemeMode {
  try {
    const savedTheme = window.localStorage.getItem('rack3d-theme')
    return savedTheme === 'light' || savedTheme === 'dark' ? savedTheme : 'dark'
  } catch {
    return 'dark'
  }
}
