/*
 * FlashArcade — prototype menu
 * SDL2 starter. No SWF playback yet.
 */
#include <SDL.h>
#include <stdio.h>

#define SCREEN_W  640
#define SCREEN_H  480

static void draw_text_placeholder(SDL_Renderer *renderer, int x, int y, const char *text) {
    /* Text rendering will be added with a bitmap font. For now, draw a simple
       marker so this file does not depend on a font library. */
    (void)text;
    SDL_Rect marker = { x, y, 8, 12 };
    SDL_SetRenderDrawColor(renderer, 230, 230, 230, 255);
    SDL_RenderFillRect(renderer, &marker);
}

int main(int argc, char **argv) {
    (void)argc; (void)argv;
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER) != 0) {
        fprintf(stderr, "SDL init failed: %s\n", SDL_GetError());
        return 1;
    }

    SDL_Window *window = SDL_CreateWindow("FlashArcade",
        SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        SCREEN_W, SCREEN_H, SDL_WINDOW_SHOWN);
    if (!window) {
        fprintf(stderr, "Window creation failed: %s\n", SDL_GetError());
        SDL_Quit();
        return 1;
    }

    SDL_Renderer *renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_ACCELERATED);
    if (!renderer) renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_SOFTWARE);
    if (!renderer) {
        fprintf(stderr, "Renderer creation failed: %s\n", SDL_GetError());
        SDL_DestroyWindow(window);
        SDL_Quit();
        return 1;
    }

    int selected = 0;
    const char *demo_titles[] = { "Papa's Pizzeria", "Garfield Games", "More Flash Games" };
    const int demo_count = 3;
    int running = 1;

    while (running) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT) running = 0;
            if (event.type == SDL_KEYDOWN) {
                if (event.key.keysym.sym == SDLK_ESCAPE) running = 0;
                if (event.key.keysym.sym == SDLK_RIGHT || event.key.keysym.sym == SDLK_DOWN)
                    selected = (selected + 1) % demo_count;
                if (event.key.keysym.sym == SDLK_LEFT || event.key.keysym.sym == SDLK_UP)
                    selected = (selected + demo_count - 1) % demo_count;
                if (event.key.keysym.sym == SDLK_RETURN)
                    printf("Selected: %s (SWF player not implemented)\n", demo_titles[selected]);
            }
            if (event.type == SDL_CONTROLLERBUTTONDOWN) {
                if (event.cbutton.button == SDL_CONTROLLER_BUTTON_DPAD_RIGHT ||
                    event.cbutton.button == SDL_CONTROLLER_BUTTON_DPAD_DOWN)
                    selected = (selected + 1) % demo_count;
                if (event.cbutton.button == SDL_CONTROLLER_BUTTON_DPAD_LEFT ||
                    event.cbutton.button == SDL_CONTROLLER_BUTTON_DPAD_UP)
                    selected = (selected + demo_count - 1) % demo_count;
                if (event.cbutton.button == SDL_CONTROLLER_BUTTON_A)
                    printf("Selected: %s (SWF player not implemented)\n", demo_titles[selected]);
                if (event.cbutton.button == SDL_CONTROLLER_BUTTON_START)
                    running = 0;
            }
        }

        SDL_SetRenderDrawColor(renderer, 12, 18, 30, 255);
        SDL_RenderClear(renderer);

        /* Placeholder card strip; real cover textures and text are next. */
        for (int i = 0; i < demo_count; ++i) {
            SDL_Rect card = { 70 + i * 165, 150, 140, 180 };
            if (i == selected) SDL_SetRenderDrawColor(renderer, 245, 165, 45, 255);
            else SDL_SetRenderDrawColor(renderer, 55, 72, 96, 255);
            SDL_RenderFillRect(renderer, &card);
            SDL_SetRenderDrawColor(renderer, 18, 24, 38, 255);
            SDL_Rect inner = { card.x + 5, card.y + 5, card.w - 10, card.h - 10 };
            SDL_RenderFillRect(renderer, &inner);
            draw_text_placeholder(renderer, card.x + 12, card.y + card.h + 12, demo_titles[i]);
        }

        SDL_RenderPresent(renderer);
        SDL_Delay(16);
    }

    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}
