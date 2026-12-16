#import <UIKit/UIKit.h>
#include <SDL3/SDL.h>

// SDL 3.2 creates its UIWindow independently of UIKit's scene connection.
static __weak UIWindowScene *gameScene;
static __weak UIWindow *gameWindow;

static void attachWindow(void)
{
    if (gameScene && gameWindow) {
        gameWindow.windowScene = gameScene;
        [gameWindow makeKeyAndVisible];
    }
}

void angel2_ios_window(SDL_Window *window)
{
    gameWindow = (__bridge UIWindow *)SDL_GetPointerProperty(
        SDL_GetWindowProperties(window), SDL_PROP_WINDOW_UIKIT_WINDOW_POINTER, NULL);
    attachWindow();
}

@interface Angel2SceneDelegate : UIResponder <UIWindowSceneDelegate>
@end

@implementation Angel2SceneDelegate
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session
      options:(UISceneConnectionOptions *)options
{
    gameScene = (UIWindowScene *)scene;
    attachWindow();
}
@end
